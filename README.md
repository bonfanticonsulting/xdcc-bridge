<p align="center">
  <img src="xdcc-bridge.png" alt="XDCC Bridge Logo" width="240" />
</p>

<h1 align="center">XDCC Bridge</h1>

<p align="center">
  <img src="https://shields.io" alt="Status: Work in Progress" />
  <img src="https://shields.io" alt="Release: Alpha" />
  <img src="https://shields.io" alt="Docker" />
</p>
> [!WARNING]
> **Project in active development (Alpha / WIP)** This bridge is currently under development and is **not yet fully functional** for stable use. Client/indexer API emulation is operational, while full IRC list scraping and advanced queue management are still being implemented.

## ✨ Features

- **Torznab Indexer Emulation:** Exposes standard Torznab endpoints to seamlessly integrate with Prowlarr, Sonarr, and Radarr.
- **qBittorrent API Compatibility:** Acts as a drop-in download client replacement using the qBittorrent WebUI API protocol.
- **Automated XDCC Transfers:** Connects to configured IRC networks and channels to handle DCC file transfers automatically.
- **Docker Ready:** Lightweight, containerized Python architecture for easy deployment on any server or NAS.

## ⚙️ Configuration

Configure the application using environment variables in your `docker-compose.yml` or a `.env` file:

| Variable | Description | Default |
| :--- | :--- | :--- |
| `PORT` | Internal port where the API server listens | `8080` |
| `IRC_SERVER` | Target IRC server address (e.g., `irc.example.net`) | `Required` |
| `IRC_PORT` | IRC server port (use `6697` for SSL) | `6667` |
| `IRC_NICKNAME` | Bot nickname used to connect to the IRC network | `xdcc-bridge` |
| `IRC_CHANNELS` | Comma-separated list of channels to join | `#channel1,#channel2` |
| `DOWNLOAD_DIR` | Path where completed DCC files are saved | `/downloads` |
| `API_KEY` | Optional API key to secure Torznab requests | `None` |

### Example `docker-compose.yml`

```yaml
services:
  xdcc-bridge:
    build: .
    container_name: xdcc-bridge
    ports:
      - "8080:8080"
    environment:
      - IRC_SERVER=irc.example.net
      - IRC_CHANNELS=#downloads
      - DOWNLOAD_DIR=/downloads
    volumes:
      - ./downloads:/downloads
    restart: unless-stopped
```

## 🗺️ Roadmap

- [x] Basic API structure (`/health`, `/api/torznab`)
- [x] Docker & Docker Compose setup
- [x] Core qBittorrent client API emulation
- [ ] Full IRC packlist scraping & indexing
- [ ] Advanced download queue & retry management
- [ ] SSL/TLS support for IRC connections
- [ ] Web UI dashboard for monitoring active transfers

## 🤝 Contributing

Contributions, issues, and feature requests are welcome! Feel free to check the [issues page](https://github.com).

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.
