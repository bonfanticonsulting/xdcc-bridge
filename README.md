<p align="center">
  <img src="xdcc-bridgelogo.png" alt="XDCC Bridge Logo" width="240" />
</p>

<h1 align="center">XDCC Bridge</h1>

<p align="center">
  <img src="https://shields.io" alt="Status: Work in Progress" />
  <img src="https://shields.io" alt="Release: Alpha" />
  <img src="https://shields.io" alt="Docker" />
</p>

> [!WARNING]
> **Progetto in fase di sviluppo attivo (Alpha / WIP)**
> Questo bridge è attualmente in corso di sviluppo e **non è ancora completamente funzionante** per un utilizzo stabile. L'emulazione delle API client/indexer è operativa, mentre lo scraping completo delle liste IRC e la gestione avanzata delle code sono in fase di implementazione.


# xdcc-bridge

Starter application for bridging XDCC/IRC downloads to Torznab and
qBittorrent-compatible clients.

## Run with Docker

```sh

docker compose build --no-cache xdcc-bridge && docker compose up -d xdcc-bridge
```

The API listens on `http://localhost:8080`. Available starter endpoints:

- `GET /health`
- `GET /api/torznab?t=caps`
- `GET /api/torznab?t=search&q=...`
- `GET /api/v2/app/version`
- `POST /api/v2/auth/login`
- `GET /api/v2/torrents/info`

IRC settings can be supplied with `IRC_HOST`, `IRC_PORT`, and `IRC_NICK`.
The Torznab search and qBittorrent torrent list currently return empty results;
connect them to a configured scraper and transfer queue to enable searches and
downloads.
