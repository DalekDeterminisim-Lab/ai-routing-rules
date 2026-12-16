# AI-Geosite Rules Audit & Conversion Report

- **Generated (UTC)**: `2026-12-16 14:35:52 UTC`
- **Strategy**: Recall-First (防止真实公网 IP / DNS / 出口地区泄露优先)
- **Core upstream (`category-ai-!cn`) raw entries**: `241`
- **Vendor geosites merged additions (outside `category-ai-!cn`)**: `0`
- **Supplement rules loaded**: `supplement-ai.txt` (29), `supplement-ecosystem.txt` (11)

## 1. Final Output Summary

| Client | File | Exact (`DOMAIN`/`HOST`) | Suffix | Keyword | Total |
| --- | --- | ---: | ---: | ---: | ---: |
| Anywhere | `AI-Geosite.arrs` | 0 (promoted: 27) | 217 | 20 | 237 |
| Quantumult X | `dist/quantumult-x/AI-Geosite.list` | 27 | 190 | 20 | 237 |
| sing-box | `dist/sing-box/AI-Geosite.json` | 27 | 190 | 20 | 237 |

## 2. Anywhere `.arrs` Semantic Promotion Record

Anywhere 原生 `.arrs` 协议（核实自 `NodePassProject/Anywhere` `RoutingRule.swift`）仅支持 4 种规则类型：`0` IPv4 CIDR、`1` IPv6 CIDR、`2` Domain Suffix、`3` Domain Keyword，不含 Exact Domain (`DOMAIN`)。
在 **Recall-First（防泄露优先）** 策略下，以下未被父后缀覆盖的精确主机名在 Quantumult X (`HOST`) 与 sing-box (`domain`) 中保持精确匹配，在 Anywhere `.arrs` 中**显式提升为 Domain Suffix (`2, <host>`)** 以避免漏匹配和出口分裂，绝不静默丢弃或隐瞒：

- `antigravity.static.usercontent.goog` (`DOMAIN` -> Anywhere `2, antigravity.static.usercontent.goog`)
- `browser-intake-datadoghq.com` (`DOMAIN` -> Anywhere `2, browser-intake-datadoghq.com`)
- `challenges.cloudflare.com` (`DOMAIN` -> Anywhere `2, challenges.cloudflare.com`)
- `copilot-proxy.githubusercontent.com` (`DOMAIN` -> Anywhere `2, copilot-proxy.githubusercontent.com`)
- `copilot-telemetry-service.githubusercontent.com` (`DOMAIN` -> Anywhere `2, copilot-telemetry-service.githubusercontent.com`)
- `copilot-telemetry.githubusercontent.com` (`DOMAIN` -> Anywhere `2, copilot-telemetry.githubusercontent.com`)
- `copilot-workspace.githubnext.com` (`DOMAIN` -> Anywhere `2, copilot-workspace.githubnext.com`)
- `copilotprodattachments.blob.core.windows.net` (`DOMAIN` -> Anywhere `2, copilotprodattachments.blob.core.windows.net`)
- `download.todesktop.com` (`DOMAIN` -> Anywhere `2, download.todesktop.com`)
- `http-intake.logs.us5.datadoghq.com` (`DOMAIN` -> Anywhere `2, http-intake.logs.us5.datadoghq.com`)
- `o1158394.ingest.us.sentry.io` (`DOMAIN` -> Anywhere `2, o1158394.ingest.us.sentry.io`)
- `o207216.ingest.sentry.io` (`DOMAIN` -> Anywhere `2, o207216.ingest.sentry.io`)
- `o207216.ingest.us.sentry.io` (`DOMAIN` -> Anywhere `2, o207216.ingest.us.sentry.io`)
- `o33249.ingest.sentry.io` (`DOMAIN` -> Anywhere `2, o33249.ingest.sentry.io`)
- `o33249.ingest.us.sentry.io` (`DOMAIN` -> Anywhere `2, o33249.ingest.us.sentry.io`)
- `openai.qualtrics.com` (`DOMAIN` -> Anywhere `2, openai.qualtrics.com`)
- `openaiapi-site.azureedge.net` (`DOMAIN` -> Anywhere `2, openaiapi-site.azureedge.net`)
- `openaiassets.blob.core.windows.net` (`DOMAIN` -> Anywhere `2, openaiassets.blob.core.windows.net`)
- `openaicom-api-bdcpf8c6d2e9atf6.z01.azurefd.net` (`DOMAIN` -> Anywhere `2, openaicom-api-bdcpf8c6d2e9atf6.z01.azurefd.net`)
- `openaicom.imgix.net` (`DOMAIN` -> Anywhere `2, openaicom.imgix.net`)
- `openaicomproductionae4b.blob.core.windows.net` (`DOMAIN` -> Anywhere `2, openaicomproductionae4b.blob.core.windows.net`)
- `ppl-ai-file-upload.s3.amazonaws.com` (`DOMAIN` -> Anywhere `2, ppl-ai-file-upload.s3.amazonaws.com`)
- `pplx-res.cloudinary.com` (`DOMAIN` -> Anywhere `2, pplx-res.cloudinary.com`)
- `production-copilot-host-westus.webpubsub.azure.com` (`DOMAIN` -> Anywhere `2, production-copilot-host-westus.webpubsub.azure.com`)
- `production-openaicom-storage.azureedge.net` (`DOMAIN` -> Anywhere `2, production-openaicom-storage.azureedge.net`)
- `rum.browser-intake-datadoghq.com` (`DOMAIN` -> Anywhere `2, rum.browser-intake-datadoghq.com`)
- `servd-anthropic-website.b-cdn.net` (`DOMAIN` -> Anywhere `2, servd-anthropic-website.b-cdn.net`)

## 3. Redundancy Deduplication Summary

- 子后缀被父后缀覆盖而去重：`22` 条
- 精确域名被父后缀覆盖而去重：`21` 条

## 4. Critical AI Service Coverage Matrix (All 3 Engines)

| Service | Probe Host | Anywhere `.arrs` | Quantumult X | sing-box |
| --- | --- | --- | --- | --- |
| ChatGPT Web | `chatgpt.com` | `suffix:chatgpt.com` | `suffix:chatgpt.com` | `suffix:chatgpt.com` |
| ChatGPT Assets | `cdn.oaistatic.com` | `suffix:oaistatic.com` | `suffix:oaistatic.com` | `suffix:oaistatic.com` |
| ChatGPT Files | `files.oaiusercontent.com` | `suffix:oaiusercontent.com` | `suffix:oaiusercontent.com` | `suffix:oaiusercontent.com` |
| ChatGPT Async WS (upstream regexp) | `chatgpt-async-webps-prod-eastus-1.webpubsub.azure.com` | `keyword:chatgpt` | `keyword:chatgpt` | `keyword:chatgpt` |
| OpenAI API / Codex | `api.openai.com` | `suffix:openai.com` | `suffix:openai.com` | `suffix:openai.com` |
| OpenAI Auth | `auth.openai.com` | `suffix:openai.com` | `suffix:openai.com` | `suffix:openai.com` |
| OpenAI Azure Assets | `openaiassets.blob.core.windows.net` | `suffix:openaiassets.blob.core.windows.net` | `exact:openaiassets.blob.core.windows.net` | `exact:openaiassets.blob.core.windows.net` |
| OpenAI Sentry (Codex) | `o207216.ingest.sentry.io` | `suffix:o207216.ingest.sentry.io` | `exact:o207216.ingest.sentry.io` | `exact:o207216.ingest.sentry.io` |
| Claude Web | `claude.ai` | `suffix:claude.ai` | `suffix:claude.ai` | `suffix:claude.ai` |
| Claude API | `api.anthropic.com` | `suffix:anthropic.com` | `suffix:anthropic.com` | `suffix:anthropic.com` |
| Claude Console | `platform.claude.com` | `suffix:claude.com` | `suffix:claude.com` | `suffix:claude.com` |
| Claude Code Docs | `code.claude.com` | `suffix:claude.com` | `suffix:claude.com` | `suffix:claude.com` |
| Claude CDN | `servd-anthropic-website.b-cdn.net` | `suffix:servd-anthropic-website.b-cdn.net` | `exact:servd-anthropic-website.b-cdn.net` | `exact:servd-anthropic-website.b-cdn.net` |
| Gemini Web | `gemini.google.com` | `suffix:google.com` | `suffix:google.com` | `suffix:google.com` |
| Gemini API | `generativelanguage.googleapis.com` | `suffix:googleapis.com` | `suffix:googleapis.com` | `suffix:googleapis.com` |
| Google AI Studio | `aistudio.google.com` | `suffix:google.com` | `suffix:google.com` | `suffix:google.com` |
| Google AI Dev | `ai.google.dev` | `suffix:google.dev` | `suffix:google.dev` | `suffix:google.dev` |
| Google Account OAuth | `accounts.google.com` | `suffix:google.com` | `suffix:google.com` | `suffix:google.com` |
| Antigravity Core | `antigravity.google` | `suffix:antigravity.google` | `suffix:antigravity.google` | `suffix:antigravity.google` |
| Antigravity API | `antigravity-pa.googleapis.com` | `suffix:googleapis.com` | `suffix:googleapis.com` | `suffix:googleapis.com` |
| Antigravity CloudCode | `daily-cloudcode-pa.googleapis.com` | `suffix:googleapis.com` | `suffix:googleapis.com` | `suffix:googleapis.com` |
| Muse (Meta AI) | `muse.ai` | `suffix:muse.ai` | `suffix:muse.ai` | `suffix:muse.ai` |
| Grok Web | `grok.com` | `suffix:grok.com` | `suffix:grok.com` | `suffix:grok.com` |
| xAI API | `api.x.ai` | `suffix:x.ai` | `suffix:x.ai` | `suffix:x.ai` |
| Grok on X | `grok.x.com` | `suffix:x.com` | `suffix:x.com` | `suffix:x.com` |
| X Account Auth | `x.com` | `suffix:x.com` | `suffix:x.com` | `suffix:x.com` |
| Cursor Web | `cursor.com` | `suffix:cursor.com` | `suffix:cursor.com` | `suffix:cursor.com` |
| Cursor API | `api2.cursor.sh` | `suffix:cursor.sh` | `suffix:cursor.sh` | `suffix:cursor.sh` |
| Cursor Marketplace | `marketplace.cursorapi.com` | `suffix:cursorapi.com` | `suffix:cursorapi.com` | `suffix:cursorapi.com` |
| Cursor Updater | `download.todesktop.com` | `suffix:download.todesktop.com` | `exact:download.todesktop.com` | `exact:download.todesktop.com` |
| Manus Web | `manus.im` | `suffix:manus.im` | `suffix:manus.im` | `suffix:manus.im` |
| Manus API | `api.manus.ai` | `suffix:manus.ai` | `suffix:manus.ai` | `suffix:manus.ai` |
| OpenRouter API | `openrouter.ai` | `suffix:openrouter.ai` | `suffix:openrouter.ai` | `suffix:openrouter.ai` |
| OpenRouter US | `us.openrouter.ai` | `suffix:openrouter.ai` | `suffix:openrouter.ai` | `suffix:openrouter.ai` |
| GitHub Copilot Proxy | `copilot-proxy.githubusercontent.com` | `suffix:copilot-proxy.githubusercontent.com` | `exact:copilot-proxy.githubusercontent.com` | `exact:copilot-proxy.githubusercontent.com` |
| Cloudflare Turnstile | `challenges.cloudflare.com` | `suffix:challenges.cloudflare.com` | `exact:challenges.cloudflare.com` | `exact:challenges.cloudflare.com` |

## 5. Domestic Direct (`CN`) Conflict Audit

> 原则：AI 规则优先级必须高于国内直连 / Country Bypass / GeoIP CN。以下记录与 CN 基线的重叠与关键词命中，确保透明可审。

### vs `geosite:cn` (110125 domains)

- **Direct identical overlap (6)**: `kimi.ai`, `minimax.io`, `moonshot.ai`, `qoder.com`, `qwen.ai`, `qwenlm.ai`
- **CN domains under AI/Ecosystem suffixes (0)**: None
- **AI domains under CN suffixes (0)**: None
- **Brand keyword hits in CN baseline (acceptable Recall-First false positives)**:
  - `aistudio` (1): `aistudio-app.com`
  - `chatgpt` (2): `cdnchatgpt.com`, `chatgptboke.com`
  - `codex` (1): `codex-watch.com`
  - `cursor` (2): `cursor.zone`, `kkcursor.com`
  - `gemini` (3): `gemini-galaxy.com`, `gemini530.net`, `itgemini.net`
  - `grok` (1): `ngrok.cc`
  - `manus` (1): `manuscripk.com`
  - `muse` (50): `3zmuseum.com`, `53museum.org`, `artmuseumonline.org`, `bjartmuseum.com`, `bpmuseum.com` ... (+45 more)
  - `openai` (3): `openai-hub.com`, `openai.wf`, `openailab.com`

### vs `geosite:geolocation-cn` (5569 domains)

- **Direct identical overlap (0)**: None
- **CN domains under AI/Ecosystem suffixes (0)**: None
- **AI domains under CN suffixes (0)**: None
- **Brand keyword hits in CN baseline (acceptable Recall-First false positives)**:
  - `muse` (2): `chnppmuseum.com`, `senmuse.com`
