# FreeFootage

**Open, license-aware video discovery for AI agents.**

FreeFootage is an independent, local-first MCP server and CLI for finding stock video with traceable licensing information. No paid API key or third-party Python runtime packages are required in v0.1. It does not copy GenFootage assets, scrape paid libraries, or generate video. The first provider is Wikimedia Commons. Search results link to original files rather than rehosting them.

## Quick start

Python 3.10+. Open a terminal in the repository root. No installation needed.

```bash
python3 -m freefootage search "data center" --resolution 1080p --aspect 16:9
python3 -m freefootage search "ocean" --resolution 4k --limit 5
python3 -m freefootage search "city" --include-review
```

Each search returns JSON with title, page ID, dimensions, duration (when present), preview/original URL, source page, license URL, author, attribution and review status. A preview may be the full original video, not a low-bandwidth derivative; WebM is common. Resolution filtering is based on actual width/height, and aspect matching allows ±5% tolerance. `2k` denotes 2560×1440 here. Results are post-filtered from one search page and may be empty or fewer than requested. Try broader keywords/filters in that case. No resolution or availability is guaranteed.

```bash
python3 -m freefootage get YOUR_NUMERIC_PAGE_ID
# After checking the original source and rights, explicitly authorize one file:
python3 -m freefootage download YOUR_NUMERIC_PAGE_ID --confirm
```

The download is capped at 500 MiB and writes both the original video and a `.license.json` record to `footage/` (or `FREEFOOTAGE_DIR`, or CLI `--output-dir`). It refuses unknown/review licenses, arbitrary URLs and overwrites. This is not a transcoder; optional FFmpeg conversion is a separate step and must preserve attribution/rights information.

## MCP integration (local stdio)

Use an absolute Python interpreter and absolute repository path. Examples below are configuration templates, not a live remote service.

Claude Code:

```bash
claude mcp add --transport stdio freefootage -- python3 -c 'import sys; sys.path.insert(0,"/ABSOLUTE/PATH/FreeFootage"); from freefootage.mcp import main; main()'
```

Codex `~/.codex/config.toml`:

```toml
[mcp_servers.freefootage]
command = "python3"
args = ["-c", "import sys; sys.path.insert(0, '/ABSOLUTE/PATH/FreeFootage'); from freefootage.mcp import main; main()"]
# Optional: configure a specific absolute output directory.
[mcp_servers.freefootage.env]
FREEFOOTAGE_DIR = "/ABSOLUTE/PATH/footage"
```

Other stdio MCP clients can use the same command and arguments. Example prompt:

> Use FreeFootage to find up to five 16:9 clips of server racks, at least 1080p. Show the source, original video link, resolution, license and required credit. Do not download anything yet. If there are no suitable clips, report that rather than making up results.

Tools: `search_footage`, `get_asset`, `download_footage`. The last requires `confirmed=true` only following an explicit user request, and always refreshes license metadata. MCP tool annotations are advisory; a host should require approval for writes. The minimal stdio implementation supports initialize, ping, tools/list and tools/call; remote Streamable HTTP, visual search, editing timeline integrations and full MCP conformance are not yet implemented.

## License and responsible use

The MIT license covers **source code only**, not third-party footage. A `candidate` status indicates recognizable CC BY or CC0 evidence, not clearance or a warranty. CC BY requires attribution, license link and indication of modifications. CC BY-SA, public domain marks, missing metadata, and extra restrictions are marked `review` and excluded from automated downloads. Inspect the original source page and verify privacy, publicity, trademarks, jurisdiction and intended use independently. Do not treat footage as documentary evidence without checking provenance. Do not bulk download or redistribute source collections. Respect Wikimedia API limits and terms.

- Commons video information: https://commons.wikimedia.org/wiki/Commons:Video
- API: https://commons.wikimedia.org/w/api.php
- Reuse guidance: https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia

## Development / verification

```bash
python3 -m unittest discover -s tests -v
```

Unit tests use synthetic API responses; no actual third-party media is included. The included MCP subprocess test exercises the actual stdio transport. Live API and host-client integration need a network-enabled smoke test before release.

## Roadmap

- [x] License-aware Commons discovery, metadata, resolution and aspect filters
- [x] Local CLI and minimal stdio MCP with guarded download
- [ ] Live API and actual Codex / Claude Code integration verification
- [ ] Browser catalog with lightweight previews and bilingual search
- [ ] Additional sources after explicit API and license review
- [ ] Optional FFmpeg normalization and Andy video production integration

## Project links

AI 酋长 Andy · [GitHub](https://github.com/AIPMAndy) · [星觉科技](https://metaver.vip/) · [AI 服务](https://www.a6no1.cn/) · 微信：AIPMAndy
