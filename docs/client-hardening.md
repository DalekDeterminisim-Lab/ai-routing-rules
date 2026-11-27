# 三端客户端防泄露与规则优先级硬化指南

> 核心原则：**规则收录 ≠ 实际防泄露成功**。防真实公网 IP / DNS / 出口地区泄露必须同时依赖规则集、客户端优先级配置与底层传输防泄露开关。以下结论均已核查对应客户端最新官方文档或源码。

---

## 一、Anywhere（iOS / iPadOS / macOS / tvOS）

源码核实基准：`NodePassProject/Anywhere`（`Documentations/Routing.md`、`ConnectionRouter.swift`、`PacketTunnelProvider.swift`、`TunnelSettings.swift`、`TCPConnection.swift`）。

### 1. 规则引擎优先级（非从上至下！）
Anywhere 采用**五层固定优先级**，高层永远压过低层（跨层不看域名长短）：
1. `ADBlock`
2. `Built-in`（内置服务规则）
3. `User`（自定义/订阅规则集，且必须分配了**显式动作**）
4. `Neutral`（任何留在 `Default` 的规则集）
5. `Country Bypass`（国家绕过/国内直连）

**必须执行的配置动作：**
- 订阅 `AI-Geosite.arrs` 后，**不要留在 `Default`**（否则落入第 4 层 Neutral）。请显式指派给**专用 AI 代理节点 / 链**（或显式 `PROXY`），使其进入第 3 层 `User`，从而**绝对高于第 5 层 `Country Bypass (CN)`**。
- **检查第 2 层 `Built-in` 冲突**：若开启了内置 `Google`、`OpenAI`、`Telegram` 等服务规则且指派了 `DIRECT` 或与 AI 不同的出口节点，第 2 层会截走第 3 层的流量，导致**出口地区分裂或直连泄露**。请将冲突的 `Built-in` 重置为 `Default`（降至第 4 层 Neutral），或与 `AI-Geosite` 绑定至同一 AI 出口节点。
- 代理模式必须使用 **Rule 模式**，且将 Tunnel 默认代理设为稳定海外代理（未匹配流量默认走 Default 代理）。

### 2. 代理故障回退能力核实（Fail-Closed）
- 源码核实（`TCPConnection.swift` `handleConnectFailure`）：代理拨号失败时直接 `abort()` 或发送 TLS Alert / 关闭连接，**不会回退至 `DIRECT`**，具备 Fail-Closed 防泄露能力。

### 3. DNS / IPv4 / IPv6 / UDP / QUIC / WebRTC 泄露核查
- **Prevent DNS Leak（必开！）**：`TunnelSettings.swift` 中默认值 `preventDNSLeak = false`。关闭时，未命中域名规则的流量会触发本地 `DNSResolver.localRequests.prewarm(domain)` 做本地解析用于 IP 回退匹配，构成直接 DNS 泄露。**必须手动开启 Prevent DNS Leak**。
- **IPv6 泄露高危告警（源码实锤）**：`PacketTunnelProvider.swift` 的 `buildTunnelSettings` 当前**仅配置了 `settings.ipv4Settings`（`NEIPv4Route.default()`），未接管 IPv6 路由**。在原生双栈网络（例如本机/路由器获取到中国移动 `2409::` 等公网 IPv6）下，系统或应用的 IPv6 流量可能绕过 TUN 隧道直接泄露真实公网 IPv6 与本地 IPv6 DNS。
  - **缓解措施**：在路由器或本机网卡关闭 IPv6（或设为 Link-Local Only），直到 Anywhere 接管 IPv6 路由或丢弃 AAAA。
- **QUIC 策略**：保持默认 `Blocked`（`quicPolicy = .blocked`），迫使 HTTP/3 降级为 TCP/TLS，避免 UDP/QUIC 绕过或 SNI 探测异常。
- **WebRTC 阻断**：保持默认开启（`blockWebRTC = true`），阻断 STUN/TURN 泄露真实公网 IP。
- **Exclude 列表与 Hide VPN Icon**：不要将任何 AI/Google/X 域名加入 `Synthetic Address Excluded Domain Suffixes`；防泄露场景下不要开启 `Hide VPN Icon`（会添加 `0.0.0.0/1` 排除路由）。

---

## 二、Quantumult X

### 1. 规则引擎优先级
Quantumult X 采用**自上而下（First-Match）**匹配。

**配置顺序要求（严格自上而下）：**
```ini
[filter_remote]
# 1. AI-Geosite 必须放在最顶部，绝对优先于国内直连、GeoIP CN 与其他分流规则
https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/dist/quantumult-x/AI-Geosite.list, tag=AI-Geosite, force-policy=AI, update-interval=86400, opt-parser=false, enabled=true

# 2. 国内直连规则放在 AI-Geosite 之后
FILTER_REGION, tag=CN, force-policy=direct, inserted-resource=true, enabled=true
FILTER_LAN, tag=LAN, force-policy=direct, inserted-resource=true, enabled=true

[filter_local]
# 阻断 QUIC（UDP 443）防止绕过或出口异常
UDP, 443, reject
# 未匹配流量默认代理（绝不 FINAL, direct）
FINAL, proxy
```

### 2. 代理故障回退与防泄露配置
- **禁止回退 DIRECT**：`[policy]` 中的 `AI` 策略组（如 `static` / `available` / `round-robin`）**严禁将 `direct` 加入候选项**；若节点故障则连接失败，不回退直连。
- **DNS 与 IPv6**：
  ```ini
  [dns]
  no-ipv6
  server=https://dns.google/dns-query
  ```
  `no-ipv6` 直接拒绝 `AAAA` 查询，彻底阻断 IPv6 泄露；所有命中代理策略的域名由远端节点解析，不触发本地 DNS 泄露。
- **WebRTC**：浏览器侧配合禁用 WebRTC 非代理 UDP，或在规则中屏蔽常见 STUN 端口（UDP 3478/19302）。

---

## 三、sing-box

### 1. 规则引擎优先级与 DNS 一致性
sing-box 在 `route.rules` 与 `dns.rules` 中均采用**自上而下（First-Match）**匹配，但**必须保证 `dns.rules` 与 `route.rules` 的 AI 规则顺序完全一致**，否则会出现本地 DNS 解析 AI 域名而连接走代理的分裂泄露。

### 2. 推荐最小完备防泄露骨架（v1.11+ / Rule Set v3）
```json
{
  "dns": {
    "servers": [
      { "tag": "dns-ai", "type": "https", "server": "dns.google", "detour": "AI" },
      { "tag": "dns-remote", "type": "https", "server": "1.1.1.1", "detour": "proxy" },
      { "tag": "dns-local", "type": "udp", "server": "223.5.5.5", "detour": "direct" }
    ],
    "rules": [
      { "rule_set": ["ai-geosite"], "server": "dns-ai" },
      { "rule_set": ["geosite-cn"], "server": "dns-local" }
    ],
    "final": "dns-remote",
    "strategy": "ipv4_only",
    "independent_cache": true
  },
  "route": {
    "rule_set": [
      {
        "tag": "ai-geosite",
        "type": "remote",
        "format": "binary",
        "url": "https://raw.githubusercontent.com/DalekDeterminisim-Lab/ai-routing-rules/main/dist/sing-box/AI-Geosite.srs",
        "download_detour": "proxy",
        "update_interval": "1d"
      }
    ],
    "rules": [
      { "protocol": "dns", "action": "hijack-dns" },
      { "protocol": "quic", "action": "reject" },
      { "port": [3478, 19302], "network": "udp", "action": "reject" },
      { "rule_set": ["ai-geosite"], "outbound": "AI" },
      { "ip_is_private": true, "outbound": "direct" },
      { "rule_set": ["geosite-cn", "geoip-cn"], "outbound": "direct" }
    ],
    "final": "proxy",
    "auto_detect_interface": true
  }
}
```

### 3. 防泄露关键点核实
- **Fail-Closed**：`AI` outbound 仅包含 AI 代理节点（或仅含代理节点的 `selector`/`urltest`），绝不包含 `direct`，节点不可用时直接返回连接失败而非回退直连。
- **IPv6 防泄露**：`dns.strategy = "ipv4_only"` 阻止 AAAA 解析；TUN 入站配置 `strict_route: true` 并配置 IPv6 地址（或阻断未代理 IPv6）防止双栈绕过。
- **QUIC / WebRTC**：通过 `{"protocol": "quic", "action": "reject"}` 与阻断 STUN UDP 端口防止泄露。
