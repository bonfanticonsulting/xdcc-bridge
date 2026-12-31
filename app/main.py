"""HTTP API exposing Torznab and a small qBittorrent-compatible surface."""

from __future__ import annotations

from fastapi import FastAPI, Query
from fastapi.responses import Response

app = FastAPI(title="XDCC Bridge", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/torznab")
async def torznab(t: str = Query(default="caps")) -> Response:
    """Serve Torznab capabilities and an empty RSS search result."""
    if t == "caps":
        body = """<?xml version="1.0" encoding="UTF-8"?>
<caps>
  <server version="0.1.0" title="XDCC Bridge"/>
  <limits max="100" default="100"/>
  <searching>
    <search available="yes" supportedParams="q"/>
  </searching>
</caps>"""
    else:
        body = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>XDCC Bridge</title>
<description>No XDCC results are configured yet.</description></channel></rss>"""
    return Response(content=body, media_type="application/xml")


@app.get("/api/v2/app/version")
async def qbittorrent_version() -> str:
    return "4.6.0"


@app.post("/api/v2/auth/login")
async def qbittorrent_login() -> Response:
    # Authentication is intentionally disabled in this starter application.
    return Response(content="Ok.", media_type="text/plain")


@app.get("/api/v2/torrents/info")
async def qbittorrent_torrents_info() -> list[dict[str, str]]:
    return []
