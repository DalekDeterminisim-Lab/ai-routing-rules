#!/usr/bin/env python3
"""
Recall-First AI Routing Rules Builder
- Core upstream: MetaCubeX/meta-rules-dat geosite category-ai-!cn + independent AI vendor geosites
- Supplements: rules/supplement-ai.txt + rules/supplement-ecosystem.txt (upstream never mutated)
- Outputs:
    1. Anywhere native .arrs   -> AI-Geosite.arrs & dist/anywhere/AI-Geosite.arrs
    2. Quantumult X filter     -> dist/quantumult-x/AI-Geosite.list
    3. sing-box rule-set JSON  -> dist/sing-box/AI-Geosite.json
    4. Audit & conflict report -> dist/audit-report.md
- Atomic replace: keeps previous valid artifacts intact on any fetch/validation error.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "sources.json"
SUPPLEMENT_FILES = [
    ROOT / "rules" / "supplement-ai.txt",
    ROOT / "rules" / "supplement-ecosystem.txt",
]

# Anywhere official limits (Documentations/Routing.md)
ANYWHERE_MAX_RULES = 100_000
ANYWHERE_MAX_VALUE_BYTES = 65_535

# Generic keywords explicitly forbidden to avoid blind over-matching
FORBIDDEN_GENERIC_KEYWORDS = {
    "ai", "api", "cdn", "auth", "cloud", "chat", "bot", "app", "web", "dev", "net", "com", "io",
}

DOMAIN_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$")
KEYWORD_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,62}$")

# Critical real-world service probes that MUST be matched across all 3 engines
COVERAGE_PROBES: List[Tuple[str, str]] = [
    ("ChatGPT Web", "chatgpt.com"),
    ("ChatGPT Assets", "cdn.oaistatic.com"),
    ("ChatGPT Files", "files.oaiusercontent.com"),
    ("ChatGPT Async WS (upstream regexp)", "chatgpt-async-webps-prod-eastus-1.webpubsub.azure.com"),
    ("OpenAI API / Codex", "api.openai.com"),
    ("OpenAI Auth", "auth.openai.com"),
    ("OpenAI Azure Assets", "openaiassets.blob.core.windows.net"),
    ("OpenAI Sentry (Codex)", "o207216.ingest.sentry.io"),
    ("Claude Web", "claude.ai"),
    ("Claude API", "api.anthropic.com"),
    ("Claude Console", "platform.claude.com"),
    ("Claude Code Docs", "code.claude.com"),
    ("Claude CDN", "servd-anthropic-website.b-cdn.net"),
    ("Gemini Web", "gemini.google.com"),
    ("Gemini API", "generativelanguage.googleapis.com"),
    ("Google AI Studio", "aistudio.google.com"),
    ("Google AI Dev", "ai.google.dev"),
    ("Google Account OAuth", "accounts.google.com"),
    ("Antigravity Core", "antigravity.google"),
    ("Antigravity API", "antigravity-pa.googleapis.com"),
    ("Antigravity CloudCode", "daily-cloudcode-pa.googleapis.com"),
    ("Muse (Meta AI)", "muse.ai"),
    ("Grok Web", "grok.com"),
    ("xAI API", "api.x.ai"),
    ("Grok on X", "grok.x.com"),
    ("X Account Auth", "x.com"),
    ("Cursor Web", "cursor.com"),
    ("Cursor API", "api2.cursor.sh"),
    ("Cursor Marketplace", "marketplace.cursorapi.com"),
    ("Cursor Updater", "download.todesktop.com"),
    ("Manus Web", "manus.im"),
    ("Manus API", "api.manus.ai"),
    ("OpenRouter API", "openrouter.ai"),
    ("OpenRouter US", "us.openrouter.ai"),
    ("GitHub Copilot Proxy", "copilot-proxy.githubusercontent.com"),
    ("Cloudflare Turnstile", "challenges.cloudflare.com"),
]

MIN_UPSTREAM_RULES = 150


@dataclass
class RuleSetIR:
    exact: Set[str] = field(default_factory=set)
    suffix: Set[str] = field(default_factory=set)
    keyword: Set[str] = field(default_factory=set)
    # Tracking metadata for auditability
    upstream_core_count: int = 0
    vendor_additions: Dict[str, List[str]] = field(default_factory=dict)
    supplement_counts: Dict[str, int] = field(default_factory=dict)
    unparsed_upstream: List[Tuple[str, str]] = field(default_factory=list)
    redundant_suffixes_removed: List[Tuple[str, str]] = field(default_factory=list)
    redundant_exacts_removed: List[Tuple[str, str]] = field(default_factory=list)
    anywhere_promoted_exacts: List[str] = field(default_factory=list)


def fetch_text(url: str, timeout: int = 20) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "ai-routing-rules-builder/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} for {url}")
            data = resp.read().decode("utf-8")
            if not data.strip():
                raise RuntimeError(f"Empty body for {url}")
            return data
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Failed to fetch {url}: {exc}") from exc


def validate_domain(domain: str, ctx: str) -> str:
    d = domain.strip().lower().rstrip(".")
    if not DOMAIN_RE.match(d):
        raise ValueError(f"Invalid domain '{domain}' in {ctx}")
    return d


def validate_keyword(kw: str, ctx: str) -> str:
    k = kw.strip().lower()
    if k in FORBIDDEN_GENERIC_KEYWORDS:
        raise ValueError(f"Forbidden generic keyword '{k}' in {ctx}")
    if not KEYWORD_RE.match(k):
        raise ValueError(f"Invalid keyword '{kw}' in {ctx}")
    return k


def parse_geosite_list(text: str, source_name: str) -> Tuple[Set[str], Set[str], List[Tuple[str, str]]]:
    exact: Set[str] = set()
    suffix: Set[str] = set()
    unparsed: List[Tuple[str, str]] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        low = line.lower()
        if low.startswith("+."):
            candidate = low[2:]
            if DOMAIN_RE.match(candidate):
                suffix.add(candidate)
            else:
                unparsed.append((source_name, line))
        elif DOMAIN_RE.match(low):
            exact.add(low)
        else:
            unparsed.append((source_name, line))
    return exact, suffix, unparsed


def parse_supplement_file(path: Path, ir: RuleSetIR) -> None:
    count = 0
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 2:
            raise ValueError(f"Malformed supplement line {path.name}:{lineno}: {raw}")
        rtype, val = parts[0].upper(), parts[1]
        ctx = f"{path.name}:{lineno}"
        if rtype == "DOMAIN":
            ir.exact.add(validate_domain(val, ctx))
        elif rtype == "DOMAIN-SUFFIX":
            ir.suffix.add(validate_domain(val, ctx))
        elif rtype == "DOMAIN-KEYWORD":
            ir.keyword.add(validate_keyword(val, ctx))
        else:
            raise ValueError(f"Unsupported supplement rule type '{rtype}' at {ctx}")
        count += 1
    ir.supplement_counts[path.name] = count


def find_covering_suffix(domain: str, suffix_set: Set[str], include_self: bool) -> str | None:
    if include_self and domain in suffix_set:
        return domain
    labels = domain.split(".")
    for i in range(1, len(labels)):
        parent = ".".join(labels[i:])
        if parent in suffix_set:
            return parent
    return None


def deduplicate_ir(ir: RuleSetIR) -> None:
    # 1. Remove suffixes already covered by a broader parent suffix
    kept_suffix: Set[str] = set()
    for s in sorted(ir.suffix):
        parent = find_covering_suffix(s, ir.suffix, include_self=False)
        if parent:
            ir.redundant_suffixes_removed.append((s, parent))
        else:
            kept_suffix.add(s)
    ir.suffix = kept_suffix

    # 2. Remove exact domains already covered by a suffix
    kept_exact: Set[str] = set()
    for e in sorted(ir.exact):
        parent = find_covering_suffix(e, ir.suffix, include_self=True)
        if parent:
            ir.redundant_exacts_removed.append((e, parent))
        else:
            kept_exact.add(e)
    ir.exact = kept_exact

    # 3. For Anywhere (.arrs has no Exact Domain type):
    # Recall-First promotes remaining uncovered exact domains to Domain Suffix explicitly
    # and records every promoted item in ir.anywhere_promoted_exacts.
    ir.anywhere_promoted_exacts = sorted(ir.exact)


def render_anywhere_arrs(ir: RuleSetIR) -> str:
    """Render native Anywhere .arrs per NodePassProject/Anywhere Documentations/Routing.md."""
    all_suffixes = sorted(ir.suffix | ir.exact)
    all_keywords = sorted(ir.keyword)
    total = len(all_suffixes) + len(all_keywords)
    if total == 0 or total > ANYWHERE_MAX_RULES:
        raise ValueError(f"Anywhere rule count out of bounds: {total}")

    lines = [
        "# AI-Geosite (Recall-First, Anti-Leak)",
        "# Core upstream: MetaCubeX/meta-rules-dat geosite category-ai-!cn + vendor geosites",
        "# Supplements: rules/supplement-ai.txt + rules/supplement-ecosystem.txt",
        "# Format spec: NodePassProject/Anywhere Documentations/Routing.md (2=Domain Suffix, 3=Domain Keyword)",
        "# Note: Assign this rule set to your dedicated AI proxy/chain (NOT Default) so it sits in User tier above Country Bypass.",
        "name = AI-Geosite",
        "routing = 0",
        "",
        f"# Domain Suffix ({len(all_suffixes)} rules, including {len(ir.anywhere_promoted_exacts)} exact hosts promoted for Recall-First)",
    ]
    for s in all_suffixes:
        if len(s.encode("utf-8")) > ANYWHERE_MAX_VALUE_BYTES:
            raise ValueError(f"Value too long for Anywhere: {s}")
        lines.append(f"2, {s}")

    lines.append("")
    lines.append(f"# Domain Keyword ({len(all_keywords)} curated brand keywords)")
    for k in all_keywords:
        lines.append(f"3, {k}")

    return "\n".join(lines) + "\n"


def render_qx_list(ir: RuleSetIR, policy: str = "AI") -> str:
    """Render Quantumult X filter_remote list preserving HOST / HOST-SUFFIX / HOST-KEYWORD."""
    lines = [
        "# AI-Geosite for Quantumult X (Recall-First, Anti-Leak)",
        "# Core upstream: MetaCubeX/meta-rules-dat geosite category-ai-!cn + vendor geosites",
        "# Tip: Use force-policy=<your-AI-policy> in [filter_remote] to override the default 'AI' policy tag.",
        "",
        f"# Exact Host ({len(ir.exact)} rules)",
    ]
    for e in sorted(ir.exact):
        lines.append(f"HOST,{e},{policy}")

    lines.append("")
    lines.append(f"# Domain Suffix ({len(ir.suffix)} rules)")
    for s in sorted(ir.suffix):
        lines.append(f"HOST-SUFFIX,{s},{policy}")

    lines.append("")
    lines.append(f"# Domain Keyword ({len(ir.keyword)} curated brand keywords)")
    for k in sorted(ir.keyword):
        lines.append(f"HOST-KEYWORD,{k},{policy}")

    return "\n".join(lines) + "\n"


def render_singbox_json(ir: RuleSetIR) -> str:
    """Render sing-box v3 headless rule-set source JSON preserving domain / domain_suffix / domain_keyword."""
    rule_obj: Dict[str, List[str]] = {}
    if ir.exact:
        rule_obj["domain"] = sorted(ir.exact)
    if ir.suffix:
        rule_obj["domain_suffix"] = sorted(ir.suffix)
    if ir.keyword:
        rule_obj["domain_keyword"] = sorted(ir.keyword)

    payload = {
        "version": 3,
        "rules": [rule_obj],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


# --- Strict output parsers / engine simulators for self-verification ---

def verify_anywhere_arrs(text: str) -> Tuple[Set[str], Set[str]]:
    """Mirror NodePassProject/Anywhere RoutingRuleParser.swift strictly (fail on any invalid line)."""
    suffixes: Set[str] = set()
    keywords: Set[str] = set()
    headers: Dict[str, str] = {}
    recognized_headers = {"name", "routing", "icon-light", "icon-dark"}

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("//"):
            continue
        if "=" in line and "," not in line.split("=", 1)[0]:
            k, v = [x.strip() for x in line.split("=", 1)]
            kl = k.lower()
            if kl not in recognized_headers:
                raise ValueError(f"Unrecognized .arrs header at line {lineno}: {line}")
            if "#" in v:
                raise ValueError(f"Inline '#' not allowed in .arrs header at line {lineno}: {line}")
            headers[kl] = v
            continue
        if "," not in line:
            raise ValueError(f"Invalid .arrs rule line {lineno}: {line}")
        prefix, val = [x.strip() for x in line.split(",", 1)]
        if prefix not in {"0", "1", "2", "3"} or not val:
            raise ValueError(f"Invalid .arrs rule type/value at line {lineno}: {line}")
        if prefix == "2":
            if val in suffixes:
                raise ValueError(f"Duplicate .arrs suffix at line {lineno}: {val}")
            suffixes.add(val)
        elif prefix == "3":
            if val in keywords:
                raise ValueError(f"Duplicate .arrs keyword at line {lineno}: {val}")
            keywords.add(val)

    if not headers.get("name"):
        raise ValueError("Missing 'name' header in .arrs")
    if len(suffixes) + len(keywords) < MIN_UPSTREAM_RULES:
        raise ValueError("Too few rules in .arrs")
    return suffixes, keywords


def verify_qx_list(text: str) -> Tuple[Set[str], Set[str], Set[str]]:
    exact, suffix, keyword = set(), set(), set()
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) != 3 or not parts[1] or not parts[2]:
            raise ValueError(f"Invalid QX line {lineno}: {line}")
        rtype, val = parts[0], parts[1]
        if rtype == "HOST":
            exact.add(val)
        elif rtype == "HOST-SUFFIX":
            suffix.add(val)
        elif rtype == "HOST-KEYWORD":
            keyword.add(val)
        else:
            raise ValueError(f"Unexpected QX rule type at line {lineno}: {line}")
    return exact, suffix, keyword


def verify_singbox_json(text: str) -> Tuple[Set[str], Set[str], Set[str]]:
    data = json.loads(text)
    if data.get("version") != 3 or not isinstance(data.get("rules"), list) or len(data["rules"]) != 1:
        raise ValueError("Invalid sing-box rule-set structure")
    rule = data["rules"][0]
    return (
        set(rule.get("domain", [])),
        set(rule.get("domain_suffix", [])),
        set(rule.get("domain_keyword", [])),
    )


def match_host(host: str, exact: Set[str], suffix: Set[str], keyword: Set[str]) -> str | None:
    h = host.lower()
    if h in exact:
        return f"exact:{h}"
    s = find_covering_suffix(h, suffix, include_self=True)
    if s:
        return f"suffix:{s}"
    for kw in sorted(keyword, key=len, reverse=True):
        if kw in h:
            return f"keyword:{kw}"
    return None


def verify_coverage(
    arrs_rules: Tuple[Set[str], Set[str]],
    qx_rules: Tuple[Set[str], Set[str], Set[str]],
    sb_rules: Tuple[Set[str], Set[str], Set[str]],
) -> List[Tuple[str, str, str, str, str]]:
    results = []
    missing = []
    for label, host in COVERAGE_PROBES:
        m_arrs = match_host(host, set(), arrs_rules[0], arrs_rules[1])
        m_qx = match_host(host, qx_rules[0], qx_rules[1], qx_rules[2])
        m_sb = match_host(host, sb_rules[0], sb_rules[1], sb_rules[2])
        results.append((label, host, m_arrs or "MISS", m_qx or "MISS", m_sb or "MISS"))
        if not (m_arrs and m_qx and m_sb):
            missing.append((label, host, m_arrs, m_qx, m_sb))
    if missing:
        raise RuntimeError(f"Coverage gate failed! Unmatched probes: {missing}")
    return results


def audit_cn_conflicts(
    ir: RuleSetIR, cn_baselines: List[Dict[str, str]]
) -> Dict[str, Dict[str, object]]:
    report: Dict[str, Dict[str, object]] = {}
    ai_all_domains = ir.exact | ir.suffix
    for item in cn_baselines:
        name = item["name"]
        text = fetch_text(item["url"])
        cn_e, cn_s, _ = parse_geosite_list(text, name)
        cn_all = cn_e | cn_s
        direct_overlap = sorted(ai_all_domains & cn_all)
        cn_under_ai_suffix = sorted(
            d for d in cn_all if d not in ir.suffix and find_covering_suffix(d, ir.suffix, include_self=False)
        )
        ai_under_cn_suffix = sorted(
            d for d in ai_all_domains if d not in cn_s and find_covering_suffix(d, cn_s, include_self=False)
        )
        kw_hits: Dict[str, List[str]] = {}
        for kw in sorted(ir.keyword):
            hits = sorted(d for d in cn_all if kw in d)
            if hits:
                kw_hits[kw] = hits
        report[name] = {
            "total_cn_domains": len(cn_all),
            "direct_overlap": direct_overlap,
            "cn_under_ai_suffix": cn_under_ai_suffix,
            "ai_under_cn_suffix": ai_under_cn_suffix,
            "keyword_hits": kw_hits,
        }
    return report


def render_audit_report(
    ir: RuleSetIR,
    coverage_rows: List[Tuple[str, str, str, str, str]],
    cn_audit: Dict[str, Dict[str, object]],
) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        "# AI-Geosite Rules Audit & Conversion Report",
        "",
        f"- **Generated (UTC)**: `{now}`",
        "- **Strategy**: Recall-First (防止真实公网 IP / DNS / 出口地区泄露优先)",
        f"- **Core upstream (`category-ai-!cn`) raw entries**: `{ir.upstream_core_count}`",
        f"- **Vendor geosites merged additions (outside `category-ai-!cn`)**: `{sum(len(v) for v in ir.vendor_additions.values())}`",
        f"- **Supplement rules loaded**: " + ", ".join(f"`{k}` ({v})" for k, v in ir.supplement_counts.items()),
        "",
        "## 1. Final Output Summary",
        "",
        "| Client | File | Exact (`DOMAIN`/`HOST`) | Suffix | Keyword | Total |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
        f"| Anywhere | `AI-Geosite.arrs` | 0 (promoted: {len(ir.anywhere_promoted_exacts)}) | {len(ir.suffix) + len(ir.exact)} | {len(ir.keyword)} | {len(ir.suffix) + len(ir.exact) + len(ir.keyword)} |",
        f"| Quantumult X | `dist/quantumult-x/AI-Geosite.list` | {len(ir.exact)} | {len(ir.suffix)} | {len(ir.keyword)} | {len(ir.exact) + len(ir.suffix) + len(ir.keyword)} |",
        f"| sing-box | `dist/sing-box/AI-Geosite.json` | {len(ir.exact)} | {len(ir.suffix)} | {len(ir.keyword)} | {len(ir.exact) + len(ir.suffix) + len(ir.keyword)} |",
        "",
        "## 2. Anywhere `.arrs` Semantic Promotion Record",
        "",
        "Anywhere 原生 `.arrs` 协议（核实自 `NodePassProject/Anywhere` `RoutingRule.swift`）仅支持 4 种规则类型：`0` IPv4 CIDR、`1` IPv6 CIDR、`2` Domain Suffix、`3` Domain Keyword，不含 Exact Domain (`DOMAIN`)。",
        "在 **Recall-First（防泄露优先）** 策略下，以下未被父后缀覆盖的精确主机名在 Quantumult X (`HOST`) 与 sing-box (`domain`) 中保持精确匹配，在 Anywhere `.arrs` 中**显式提升为 Domain Suffix (`2, <host>`)** 以避免漏匹配和出口分裂，绝不静默丢弃或隐瞒：",
        "",
    ]
    for host in ir.anywhere_promoted_exacts:
        lines.append(f"- `{host}` (`DOMAIN` -> Anywhere `2, {host}`)")

    if ir.unparsed_upstream:
        lines.extend(["", "### Unparsed Upstream Entries", ""])
        for src, raw in ir.unparsed_upstream:
            lines.append(f"- `{src}`: `{raw}`")

    lines.extend([
        "",
        "## 3. Redundancy Deduplication Summary",
        "",
        f"- 子后缀被父后缀覆盖而去重：`{len(ir.redundant_suffixes_removed)}` 条",
        f"- 精确域名被父后缀覆盖而去重：`{len(ir.redundant_exacts_removed)}` 条",
        "",
        "## 4. Critical AI Service Coverage Matrix (All 3 Engines)",
        "",
        "| Service | Probe Host | Anywhere `.arrs` | Quantumult X | sing-box |",
        "| --- | --- | --- | --- | --- |",
    ])
    for label, host, m_arrs, m_qx, m_sb in coverage_rows:
        lines.append(f"| {label} | `{host}` | `{m_arrs}` | `{m_qx}` | `{m_sb}` |")

    lines.extend([
        "",
        "## 5. Domestic Direct (`CN`) Conflict Audit",
        "",
        "> 原则：AI 规则优先级必须高于国内直连 / Country Bypass / GeoIP CN。以下记录与 CN 基线的重叠与关键词命中，确保透明可审。",
        "",
    ])
    for name, info in cn_audit.items():
        lines.append(f"### vs `{name}` ({info['total_cn_domains']} domains)")
        lines.append("")
        lines.append(f"- **Direct identical overlap ({len(info['direct_overlap'])})**: " + (
            ", ".join(f"`{d}`" for d in info["direct_overlap"]) if info["direct_overlap"] else "None"
        ))
        lines.append(f"- **CN domains under AI/Ecosystem suffixes ({len(info['cn_under_ai_suffix'])})**: " + (
            ", ".join(f"`{d}`" for d in info["cn_under_ai_suffix"][:20]) + (
                f" ... (+{len(info['cn_under_ai_suffix']) - 20} more)" if len(info["cn_under_ai_suffix"]) > 20 else ""
            ) if info["cn_under_ai_suffix"] else "None"
        ))
        lines.append(f"- **AI domains under CN suffixes ({len(info['ai_under_cn_suffix'])})**: " + (
            ", ".join(f"`{d}`" for d in info["ai_under_cn_suffix"][:20]) if info["ai_under_cn_suffix"] else "None"
        ))
        kw_hits: Dict[str, List[str]] = info["keyword_hits"]
        if kw_hits:
            lines.append("- **Brand keyword hits in CN baseline (acceptable Recall-First false positives)**:")
            for kw, hits in kw_hits.items():
                sample = ", ".join(f"`{h}`" for h in hits[:5])
                extra = f" ... (+{len(hits) - 5} more)" if len(hits) > 5 else ""
                lines.append(f"  - `{kw}` ({len(hits)}): {sample}{extra}")
        else:
            lines.append("- **Brand keyword hits in CN baseline**: None")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def atomic_publish(staging: Path, targets: List[Tuple[Path, Path]]) -> None:
    for src, dst in targets:
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp_dst = dst.with_suffix(dst.suffix + ".tmp")
        shutil.copy2(src, tmp_dst)
        os.replace(tmp_dst, dst)


def main() -> int:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    ir = RuleSetIR()

    # 1. Fetch & parse core upstream category-ai-!cn
    core_cfg = cfg["core_upstream"]
    core_text = fetch_text(core_cfg["url"])
    core_exact, core_suffix, core_unparsed = parse_geosite_list(core_text, core_cfg["name"])
    ir.upstream_core_count = len(core_exact) + len(core_suffix)
    if ir.upstream_core_count < MIN_UPSTREAM_RULES:
        raise RuntimeError(
            f"Core upstream rule count abnormally low ({ir.upstream_core_count} < {MIN_UPSTREAM_RULES}); aborting to preserve last valid rules."
        )
    ir.exact.update(core_exact)
    ir.suffix.update(core_suffix)
    ir.unparsed_upstream.extend(core_unparsed)

    # 2. Fetch & merge independent AI vendor geosites (catches any gap in category-ai-!cn)
    core_all = core_exact | core_suffix
    for vendor in cfg["vendor_upstreams"]:
        vname, vurl = vendor["name"], vendor["url"]
        vtext = fetch_text(vurl)
        ve, vs, vu = parse_geosite_list(vtext, vname)
        ir.unparsed_upstream.extend(vu)
        added = sorted((ve | vs) - core_all)
        if added:
            ir.vendor_additions[vname] = added
        ir.exact.update(ve)
        ir.suffix.update(vs)

    # 3. Load independent supplement files (never mutate upstream)
    for spath in SUPPLEMENT_FILES:
        parse_supplement_file(spath, ir)

    # 4. Deduplicate & record Anywhere promotions
    deduplicate_ir(ir)

    # 5. Render all three client formats
    arrs_text = render_anywhere_arrs(ir)
    qx_text = render_qx_list(ir, policy="AI")
    sb_text = render_singbox_json(ir)

    # 6. Strict format & engine-simulation verification gates
    arrs_parsed = verify_anywhere_arrs(arrs_text)
    qx_parsed = verify_qx_list(qx_text)
    sb_parsed = verify_singbox_json(sb_text)
    coverage_rows = verify_coverage(arrs_parsed, qx_parsed, sb_parsed)

    # 7. Domestic CN conflict audit
    cn_audit = audit_cn_conflicts(ir, cfg["cn_audit_baselines"])
    report_text = render_audit_report(ir, coverage_rows, cn_audit)

    # 8. Atomic publish (only reached if every single check passed)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        f_arrs = tmp / "AI-Geosite.arrs"
        f_qx = tmp / "AI-Geosite.list"
        f_sb = tmp / "AI-Geosite.json"
        f_rep = tmp / "audit-report.md"

        f_arrs.write_text(arrs_text, encoding="utf-8")
        f_qx.write_text(qx_text, encoding="utf-8")
        f_sb.write_text(sb_text, encoding="utf-8")
        f_rep.write_text(report_text, encoding="utf-8")

        atomic_publish(
            tmp,
            [
                (f_arrs, ROOT / "AI-Geosite.arrs"),
                (f_arrs, ROOT / "dist" / "anywhere" / "AI-Geosite.arrs"),
                (f_qx, ROOT / "dist" / "quantumult-x" / "AI-Geosite.list"),
                (f_sb, ROOT / "dist" / "sing-box" / "AI-Geosite.json"),
                (f_rep, ROOT / "dist" / "audit-report.md"),
            ],
        )

    print(
        f"OK: Built AI-Geosite successfully | "
        f"Anywhere={len(arrs_parsed[0]) + len(arrs_parsed[1])} "
        f"(suffix={len(arrs_parsed[0])}, keyword={len(arrs_parsed[1])}, promoted_exact={len(ir.anywhere_promoted_exacts)}) | "
        f"QX={len(qx_parsed[0]) + len(qx_parsed[1]) + len(qx_parsed[2])} | "
        f"sing-box={len(sb_parsed[0]) + len(sb_parsed[1]) + len(sb_parsed[2])} | "
        f"Coverage probes={len(coverage_rows)}/{len(coverage_rows)} PASS"
    )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"ERROR: Build aborted (previous valid rules preserved): {exc}", file=sys.stderr)
        sys.exit(1)
