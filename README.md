# AI-Geosite 自动更新分流规则（Recall-First 防泄露优先）

基于权威 GeoSite 上游数据构建的多客户端 AI 分流规则自动更新系统，将**防止真实公网 IP、DNS 及出口地区泄露**作为首要目标。

## 设计优先级

`防止真实 IP 和 DNS 泄露 > AI 出口一致性 > 业务覆盖完整性 > 分类精确度 > 规则数量及维护成本`

## 核心特性

1. **权威 GeoSite 上游驱动**：以 `MetaCubeX/meta-rules-dat` 的 `category-ai-!cn.list` 为核心，同时合并 19 个主要 AI 厂商独立 GeoSite 分类补齐潜在遗漏，不使用 blackmatrix7 等第三方聚合规则。
2. **独立补充规则（不篡改上游）**：
   - [`rules/supplement-ai.txt`](rules/supplement-ai.txt)：确有证据支持的上游遗漏（如 `manus.ai`、`github.ai`）、认证/遥测/人机验证/更新关联域名（如 `challenges.cloudflare.com`、`workos.com`、`statsigapi.net` 等），以及经过 CN 误伤审查的品牌关键词（`openai`、`chatgpt`、`claude`、`anthropic`、`gemini`、`codex`、`muse`、`antigravity`、`cursor`、`openrouter`、`manus` 等）。
   - [`rules/supplement-ecosystem.txt`](rules/supplement-ecosystem.txt)：高度耦合生态统一出口（Google 生态与 X 生态基础设施），避免账号认证与主业务出口分裂。
3. **三端原生语义输出**：
   - **Anywhere**: [`AI-Geosite.arrs`](AI-Geosite.arrs)（同时镜像至 `dist/anywhere/AI-Geosite.arrs`）
   - **Quantumult X**: [`dist/quantumult-x/AI-Geosite.list`](dist/quantumult-x/AI-Geosite.list)
   - **sing-box**: [`dist/sing-box/AI-Geosite.json`](dist/sing-box/AI-Geosite.json)（GitHub Actions 同步编译为 `dist/sing-box/AI-Geosite.srs`）
   - **审计与冲突报告**: [`dist/audit-report.md`](dist/audit-report.md)
4. **故障安全与质量门禁**：
   - 纯 Python 3 标准库，零外部依赖。
   - 原子化发布：上游拉取失败、规则数异常、语法解析失败、泛化关键词侵入或 36 个关键 AI 服务探针任一漏匹配时立即中止，完整保留上一份有效规则。
   - GitHub Actions 每日定时更新，仅规则发生实质变化时提交。

## 远程订阅地址

- **Anywhere (`.arrs`)**:
  `https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/AI-Geosite.arrs`
- **Anywhere 一键导入 Deep Link**:
  `anywhere://add-rule-set?link=https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/AI-Geosite.arrs`
- **Quantumult X**:
  `https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/dist/quantumult-x/AI-Geosite.list`
- **sing-box (`.srs` / `.json`)**:
  `https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/dist/sing-box/AI-Geosite.srs`
  `https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/dist/sing-box/AI-Geosite.json`

## 本地构建与真实连接防泄露验证

```bash
# 重新拉取上游、生成三端规则与审计报告
python3 scripts/build_rules.py

# 开启/关闭代理后，执行真实 DNS (A/AAAA) 与出口路径防泄露检测
python3 scripts/verify_leaks.py
```

客户端优先级、Fail-Closed 核实与 DNS/IPv6/QUIC/WebRTC 防泄露硬化配置详见 [`docs/client-hardening.md`](docs/client-hardening.md)。
