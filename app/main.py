import os
from urllib.parse import parse_qs, urlparse
from fastapi import FastAPI, Form, Query
from fastapi.responses import PlainTextResponse, Response
import httpx

app = FastAPI(title="XDCC Bridge", version="0.2.0")
XDCC_URL = os.getenv("XDCC_DOWNLOADER_URL", "http://xdccdownloader:8888")
SAVE_DIR = "/data/downloads/xdcc"
JOBS: dict[str, dict] = {}
CAT_STORE: dict[str, dict] = {
    "prowlarr": {"name": "prowlarr", "savePath": SAVE_DIR},
    "xdcc": {"name": "xdcc", "savePath": SAVE_DIR},
}


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/api/torznab")
@app.get("/api")
async def torznab(t: str = Query("caps"), q: str = Query("")):
    if t == "caps":
        xml = '<caps><server title="XDCC Bridge"/><limits max="100" default="100"/><searching><search available="yes" supportedParams="q"/><tv-search available="yes" supportedParams="q,season,ep"/><movie-search available="yes" supportedParams="q"/><audio-search available="yes" supportedParams="q"/></searching><categories><category id="2000" name="Movies"/><category id="3000" name="Audio"/><category id="5000" name="TV"/><category id="6000" name="XXX"/></categories></caps>'
        return Response(content=xml, media_type="application/xml")
    xml = '<rss version="2.0" xmlns:torznab="http://torznab.com"><channel><title>XDCC Bridge</title></channel></rss>'
    return Response(content=xml, media_type="application/xml")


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
