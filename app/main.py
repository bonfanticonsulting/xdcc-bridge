"""Main FastAPI application bridging Torznab and qBittorrent APIs with XDCC Downloader V2."""

import ast
import asyncio
import hashlib
import json
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib.parse import parse_qs, quote, urlparse

import httpx
from fastapi import FastAPI, Form, Query
from fastapi.responses import PlainTextResponse, Response

# Initialize FastAPI application
app = FastAPI(title="XDCC Bridge", version="0.3.0")

# Configuration from environment variables
XDCC_URL = os.getenv("XDCC_DOWNLOADER_URL", "http://192.168.1.33:8881")
SAVE_DIR = os.getenv("DOWNLOAD_DIR", "/data/downloads/xdcc")

# In-memory state storage for active jobs and categories
JOBS: dict[str, dict] = {}
CAT_STORE: dict[str, dict] = {
    "prowlarr": {"name": "prowlarr", "savePath": SAVE_DIR},
    "xdcc": {"name": "xdcc", "savePath": SAVE_DIR},
}


def _parse_xdcc_json(raw_text: str):
    """Safely parse JSON or Python-dict style strings returned by XDCC Downloader."""
    text = raw_text.strip()
    if not text:
        return {}
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        try:
            return ast.literal_eval(text)
        except Exception:
            return {}


async def search_xdcc_backend(query: str) -> list[dict]:
    """Trigger an async search on XDCC Downloader V2 and poll until completion."""
    if not query.strip():
        return []

    async with httpx.AsyncClient(base_url=XDCC_URL, timeout=15.0, follow_redirects=True) as client:
        try:
            # Initialize UI session cookies first
            await client.get("/ui")
            await client.get("/search_json", params={"query": query})

            for _ in range(20):
                await asyncio.sleep(1.0)
                state_res = await client.get("/search_state_json")
                data = _parse_xdcc_json(state_res.text)
                if isinstance(data, dict):
                    progress = int(data.get("progress", 0))
                    if progress >= 100:
                        return data.get("results_list", [])
        except Exception:
            return []

    return []


# ---------------------------------------------------------------------------
# Health Check
# ---------------------------------------------------------------------------
@app.get("/health")
async def health():
    """Return service health status for container orchestration."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# Torznab Indexer API Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/torznab")
@app.get("/api")
async def torznab(t: str = Query("caps"), q: str = Query("")):
    """Handle Torznab capability queries and search requests."""
    if t == "caps":
        root = ET.Element("caps")
        ET.SubElement(root, "server", title="XDCC Bridge")
        ET.SubElement(root, "limits", max="100", default="100")

        srch = ET.SubElement(root, "searching")
        for mode in ["search", "tv-search", "movie-search", "audio-search"]:
            ET.SubElement(srch, mode, available="yes", supportedParams="q")

        cats = ET.SubElement(root, "categories")
        for cid, cname in [("2000", "Movies"), ("3000", "Audio"), ("5000", "TV"), ("6000", "XXX")]:
            ET.SubElement(cats, "category", id=cid, name=cname)

        return Response(content=ET.tostring(root, encoding="unicode"), media_type="application/xml")

    # Build RSS/Torznab search response
    ns = "http://torznab.com"
    rss = ET.Element("rss", {"version": "2.0", "xmlns:torznab": ns})
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = "XDCC Bridge"

    if not q.strip():
        # Return a dummy item when Arr apps run an empty test query
        item = ET.SubElement(ch, "item")
        ET.SubElement(item, "title").text = "Test.Release.2026.1080p.mkv"
        ET.SubElement(item, "guid").text = "xdcc-test-0001"
        ET.SubElement(item, "pubDate").text = format_datetime(datetime.now(timezone.utc))
        uri = (
            "magnet:?xt=urn:btih:00000000000000000000000000000001"
            "&dn=Test.mkv&irc=irc.example.net&chan=downloads&bot=TestBot&pack=1&size=1000"
        )
        ET.SubElement(item, "link").text = uri
        ET.SubElement(item, "enclosure", url=uri, length="1048576000", type="application/x-bittorrent")
        for cat_id in ["2000", "3000", "5000", "6000"]:
            ET.SubElement(item, f"{{{ns}}}attr", name="category", value=cat_id)
        return Response(content=ET.tostring(rss, encoding="unicode"), media_type="application/xml")

    results = await search_xdcc_backend(q)
    now_str = format_datetime(datetime.now(timezone.utc))

    for res in results:
        srv = str(res.get("server_name", ""))
        chan = str(res.get("channel_name", ""))
        bot = str(res.get("bot_name", ""))
        pack = str(res.get("packet_no", ""))
        fname = str(res.get("file_name", "unknown.mkv"))
        size_mb = str(res.get("size_MB", "0"))

        try:
            size_bytes = int(float(size_mb) * 1024 * 1024)
        except ValueError:
            size_bytes = 0

        btih = hashlib.sha1(f"{srv}:{chan}:{bot}:{pack}".encode("utf-8")).hexdigest()
        uri = (
            f"magnet:?xt=urn:btih:{btih}"
            f"&dn={quote(fname)}"
            f"&irc={quote(srv)}"
            f"&chan={quote(chan)}"
            f"&bot={quote(bot)}"
            f"&pack={quote(pack)}"
            f"&size={quote(size_mb)}"
        )

        item = ET.SubElement(ch, "item")
        ET.SubElement(item, "title").text = fname
        ET.SubElement(item, "guid").text = btih
        ET.SubElement(item, "pubDate").text = now_str
        ET.SubElement(item, "link").text = uri
        ET.SubElement(item, "enclosure", url=uri, length=str(size_bytes), type="application/x-bittorrent")
        for cat_id in ["2000", "3000", "5000", "6000"]:
            ET.SubElement(item, f"{{{ns}}}attr", name="category", value=cat_id)

    return Response(content=ET.tostring(rss, encoding="unicode"), media_type="application/xml")


# ---------------------------------------------------------------------------
# qBittorrent WebUI API Emulation Endpoints
# ---------------------------------------------------------------------------
@app.post("/api/v2/auth/login")
async def qb_login():
    """Emulate qBittorrent login and set a dummy session cookie."""
    res = PlainTextResponse("Ok.")
    res.set_cookie(key="SID", value="xdcc_bridge_session")
    return res


@app.get("/api/v2/app/version")
async def qb_version():
    """Return emulated qBittorrent client version."""
    return PlainTextResponse("v4.6.0")


@app.get("/api/v2/app/webapiVersion")
async def qb_webapi():
    """Return emulated qBittorrent WebAPI version."""
    return PlainTextResponse("2.9.3")


@app.get("/api/v2/app/preferences")
async def qb_prefs():
    """Return client save path preferences."""
    return {"save_path": SAVE_DIR, "temp_path_enabled": False}


@app.get("/api/v2/torrents/categories")
async def get_cats():
    """Return configured download categories."""
    return CAT_STORE


@app.post("/api/v2/torrents/createCategory")
@app.post("/api/v2/torrents/editCategory")
async def save_cat(category: str = Form(""), savePath: str = Form("")):
    """Create or update a download category."""
    if category:
        CAT_STORE[category] = {"name": category, "savePath": savePath or SAVE_DIR}
    return PlainTextResponse("Ok.")


@app.post("/api/v2/torrents/add")
async def qb_add(urls: str = Form(""), category: str = Form("xdcc")):
    """Parse incoming magnet links and forward XDCC download jobs to XDCC Downloader V2."""
    for link in urls.splitlines():
        if not link.strip():
            continue

        params = parse_qs(urlparse(link.strip()).query)
        job_id = params.get("xt", ["urn:btih:0000"])[0].split(":")[-1]

        payload = {
            "server_name": params.get("irc", [""])[0],
            "channel_name": params.get("chan", [""])[0],
            "bot_name": params.get("bot", [""])[0],
            "packet_no": params.get("pack", [""])[0],
            "file_name": params.get("dn", ["xdcc_file"])[0],
            "size_MB": params.get("size", ["0"])[0],
        }

        JOBS[job_id] = {
            "hash": job_id,
            "name": payload["file_name"],
            "progress": 0.1,
            "state": "downloading",
            "save_path": SAVE_DIR,
            "category": category,
        }

        async with httpx.AsyncClient(base_url=XDCC_URL, timeout=10.0, follow_redirects=True) as client:
            try:
                await client.get("/ui")
                await client.post("/download_json", json=payload)
            except Exception:
                pass

    return PlainTextResponse("Ok.")


@app.get("/api/v2/torrents/info")
async def qb_info():
    """Return the list of all active and tracked jobs, syncing status with XDCC Downloader."""
    if JOBS:
        async with httpx.AsyncClient(base_url=XDCC_URL, timeout=10.0, follow_redirects=True) as client:
            try:
                await client.get("/ui")
                res = await client.get("/download_list_json")
                dl_list = _parse_xdcc_json(res.text)
                if isinstance(dl_list, list):
                    active_by_name = {
                        str(item.get("file_name", item.get("name", ""))): item
                        for item in dl_list
                        if isinstance(item, dict)
                    }
                    for job in JOBS.values():
                        fname = job["name"]
                        if fname in active_by_name:
                            remote = active_by_name[fname]
                            status_str = str(remote.get("status", remote.get("state", ""))).lower()
                            try:
                                perc = float(str(remote.get("progress", remote.get("perc", 10))).replace("%", ""))
                            except ValueError:
                                perc = 10.0

                            if perc >= 100 or any(k in status_str for k in ("complet", "done", "finish")):
                                job["progress"] = 1.0
                                job["state"] = "pausedUP"
                            else:
                                job["progress"] = round(min(perc / 100.0, 0.99), 2)
                                job["state"] = "downloading"
                        elif os.path.exists(os.path.join(SAVE_DIR, fname)):
                            job["progress"] = 1.0
                            job["state"] = "pausedUP"
            except Exception:
                pass

    return list(JOBS.values())
