# FreeFootage · AI 视频素材开源工具

让 AI Agent 寻找免费高清视频，保留来源、作者和授权依据。独立项目；第一版接入 Wikimedia Commons，不复制 GenFootage 素材，不绕过付费或版权限制。软件代码采用 MIT，素材遵循各自许可证。

## 立即使用

需要 Python 3.10+，无需安装第三方 Python 包。在项目目录运行：

```bash
python3 -m freefootage search "city skyline" --resolution 1080p --aspect 9:16
python3 -m freefootage search "ocean waves" --resolution 4k
python3 -m freefootage get YOUR_NUMERIC_PAGE_ID
python3 -m freefootage download YOUR_NUMERIC_PAGE_ID --confirm
```

搜索只查询首批候选素材，可能没有合适结果。`candidate` 仅表示识别到 CC BY 或 CC0 证据，并非商用担保；请打开原始页面核验作者、许可、隐私、肖像权、商标和具体使用场景。CC BY 须署名、附许可证链接、注明修改。CC BY-SA 和不明许可标为 `review`，不自动下载。下载前必须得到用户明确许可，单文件不超过 500 MiB，保存原始文件和授权记录，不覆盖已有文件。

## 接入 AI

使用 `python3 -m freefootage mcp` 启动本地 stdio 服务。具体 Codex / Claude Code 配置见英文 [README](README.md#MCP-integration-local-stdio)。

提示词：
> 用 FreeFootage 找 5 条适合 AI 科技类短视频的 9:16、1080P 以上素材，输出来源、分辨率、播放地址、授权及署名要求。先不要下载；没有符合条件的就直说。

## 当前边界

首版仅提供本地 CLI/MCP；没有公网素材站、图搜或 AI 生视频。原始 WebM 预览可能较大。已有离线测试，真实联网 API 和实际 Codex/Claude Code 宿主接入仍需验收。

AI 酋长 Andy · [GitHub](https://github.com/AIPMAndy) · [星觉科技](https://metaver.vip/) · [AI 服务](https://www.a6no1.cn/) · 微信：AIPMAndy
