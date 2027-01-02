"""Main FastAPI application bridging Torznab and qBittorrent APIs with XDCC."""
import os
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import format_datetime
from urllib.parse import parse_qs, urlparse
import httpx
from fastapi import FastAPI, Form, Query
from fastapi.responses import PlainTextResponse, Response

Initialize FastAPI application

app = FastAPI(title="XDCC Bridge", version="0.2.0")

Configuration from environment variables

XDCC_URL = os.getenv("XDCC_DOWNLOADER_URL", "http://xdccdownloader:8888")
SAVE_DIR = os.getenv("DOWNLOAD_DIR", "/data/downloads/xdcc")

In-memory state storage for active jobs and categories

JOBS: dict[str, dict] = {}
CAT_STORE: dict[str, dict] = {
"prowlarr": {"name": "prowlarr", "savePath": SAVE_DIR},
"xdcc": {"name": "xdcc", "savePath": SAVE_DIR},
}

---------------------------------------------------------------------------


Health Check


---------------------------------------------------------------------------

@app.get("/health")
async def health():
"""Return service health status for container orchestration."""
return {"status": "ok"}

---------------------------------------------------------------------------


Torznab Indexer API Endpoints


---------------------------------------------------------------------------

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

Build RSS/Torznab search response

ns = "http://torznab.com"
rss = ET.Element("rss", {"version": "2.0", "xmlns:torznab": ns})
ch = ET.SubElement(rss, "channel")
ET.SubElement(ch, "title").text = "XDCC Bridge"

Placeholder item for testing indexer integration

item = ET.SubElement(ch, "item")
ET.SubElement(item, "title").text = f"{q or 'Test.Release.2026.1080p'}.mkv"
ET.SubElement(item, "guid").text = "xdcc-test-0001"
ET.SubElement(item, "pubDate").text = format_datetime(datetime.now(timezone.utc))
uri = (
"magnet:?xt=urn:btih:00000000000000000000000000000001"
"&dn=Test.mkv&irc=irc.example.net&chan=downloads&bot=TestBot&pack=1"
)
ET.SubElement(item, "link").text = uri
ET.SubElement(item, "enclosure", url=uri, length="1048576000", type="application/x-bittorrent")
for cat_id in ["2000", "3000", "5000", "6000"]:
ET.SubElement(item, f"{{{ns}}}attr", name="category", value=cat_id)
return Response(content=ET.tostring(rss, encoding="unicode"), media_type="application/xml")

---------------------------------------------------------------------------


qBittorrent WebUI API Emulation Endpoints


---------------------------------------------------------------------------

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
"""Parse incoming magnet links and forward XDCC download jobs."""
for link in urls.splitlines():
if not link.strip():
continue
params = parse_qs(urlparse(link.strip()).query)
job_id = params.get("xt", ["urn:btih:0000"])[0].split(":")[-1]
payload = {
    "server": params.get("irc", [""])[0],
    "channel": params.get("chan", [""])[0],
    "bot": params.get("bot", [""])[0],
    "pack": params.get("pack", [""])[0],
}

Register job in memory

JOBS[job_id] = {
"hash": job_id,
"name": params.get("dn", ["xdcc_file"]),
"progress": 0.1,
"state": "downloading",
"save_path": SAVE_DIR,
"category": category,
}
# Forward request to the external XDCC downloader service
async with httpx.AsyncClient(timeout=10.0) as client:
    try:
        await client.post(f"{XDCC_URL}/api/download", json=payload)
    except Exception:
        pass
return PlainTextResponse("Ok.")
@app.get("/api/v2/torrents/info")
async def qb_info():
"""Return the list of all active and tracked jobs."""
return list(JOBS.values())
    ns = "http://torznab.com"
    rss = ET.Element("rss", {"version": "2.0", "xmlns:torznab": ns})
    ch = ET.SubElement(rss, "channel")
    ET.SubElement(ch, "title").text = "XDCC Bridge"
    item = ET.SubElement(ch, "item")
    ET.SubElement(item, "title").text = f"{q or 'Test.Release.2026.1080p'}.mkv"
    ET.SubElement(item, "guid").text = "xdcc-test-0001"
    ET.SubElement(item, "pubDate").text = format_datetime(datetime.now(timezone.utc))
    uri = "magnet:?xt=urn:btih:00000000000000000000000000000001&dn=Test.mkv&irc=irc.arabaphenix.it&chan=arabafenice&bot=TestBot&pack=1"
    ET.SubElement(item, "link").text = uri
    ET.SubElement(item, "enclosure", url=uri, length="1048576000", type="application/x-bittorrent")
    for c in ["2000", "3000", "5000", "6000"]:
        ET.SubElement(item, f"{{{ns}}}attr", name="category", value=c)
    return Response(content=ET.tostring(rss, encoding="unicode"), media_type="application/xml")

@app.post("/api/v2/auth/login")
async def qb_login():
    res = PlainTextResponse("Ok.")
    res.set_cookie(key="SID", value="xdcc_bridge_session")
    return res

@app.get("/api/v2/app/version")
async def qb_version():
    return PlainTextResponse("v4.6.0")

@app.get("/api/v2/app/webapiVersion")
async def qb_webapi():
    return PlainTextResponse("2.9.3")

@app.get("/api/v2/app/preferences")
async def qb_prefs():
    return {"save_path": SAVE_DIR, "temp_path_enabled": False}

@app.get("/api/v2/torrents/categories")
async def get_cats():
    return CAT_STORE

@app.post("/api/v2/torrents/createCategory")
@app.post("/api/v2/torrents/editCategory")
async def save_cat(category: str = Form(""), savePath: str = Form("")):
    if category:
        CAT_STORE[category] = {"name": category, "savePath": savePath or SAVE_DIR}
    return PlainTextResponse("Ok.")

@app.post("/api/v2/torrents/add")
async def qb_add(urls: str = Form(""), category: str = Form("xdcc")):
    for link in urls.splitlines():
        if not link.strip():
            continue
        params = parse_qs(urlparse(link.strip()).query)
        job_id = params.get("xt", ["urn:btih:0000"])[0].split(":")[-1]
        payload = {
            "server": params.get("irc", [""])[0],
            "channel": params.get("chan", [""])[0],
            "bot": params.get("bot", [""])[0],
            "pack": params.get("pack", [""])[0],
        }
        JOBS[job_id] = {"hash": job_id, "name": params.get("dn", ["xdcc_file"])[0], "progress": 0.1, "state": "downloading", "save_path": SAVE_DIR, "category": category}
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                await client.post(f"{XDCC_URL}/api/download", json=payload)
            except Exception:
                pass
    return PlainTextResponse("Ok.")

@app.get("/api/v2/torrents/info")
async def qb_info():
    return list(JOBS.values())
