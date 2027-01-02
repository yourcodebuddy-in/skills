"""Offline local codebase and built-HTML SEO/AI-readiness scanner (zero dependencies)."""

from __future__ import annotations

import json
import posixpath
import re
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

from html_audit import PROMPT_INJECTION_PATTERNS, RETIRED_GOOGLE_SCHEMA, audit_html
from robots_check import analyze_robots_text

SKIP_DIRS = {
    ".git", "node_modules", ".next", ".nuxt", ".svelte-kit", ".turbo", ".cache",
    "__pycache__", ".venv", "venv", "vendor", "coverage", ".astro",
}

BUILD_OUTPUT_DIRS = ("dist", "build", "out", "_site", "public")

FRAMEWORK_DEPS = {
    "next": "Next.js",
    "astro": "Astro",
    "nuxt": "Nuxt",
    "@sveltejs/kit": "SvelteKit",
    "@remix-run/react": "Remix",
    "react-router": "React Router",
    "@docusaurus/core": "Docusaurus",
    "vitepress": "VitePress",
    "gatsby": "Gatsby",
    "@11ty/eleventy": "Eleventy",
    "vite": "Vite",
}

SOURCE_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".astro", ".vue", ".svelte", ".html", ".njk", ".hbs", ".erb", ".py"}

FAKE_FRESHNESS_RE = re.compile(
    r"(?:dateModified|lastmod|last[_-]?updated)[^\n]{0,60}(?:new\s+Date\s*\(\s*\)|Date\.now\s*\(|datetime\.now\s*\(|date\.today\s*\()",
    re.I,
)
RETIRED_SCHEMA_RE = re.compile(
    r'["\']@type["\']\s*:\s*["\'](' + "|".join(RETIRED_GOOGLE_SCHEMA.keys()) + r')["\']'
)
REL_PREV_NEXT_RE = re.compile(r'rel\s*=\s*["\'](?:prev|next)["\']', re.I)
NOINDEX_META_RE = re.compile(r'noindex', re.I)
CATCHALL_ROUTE_RE = re.compile(r'\[\.{3}[^\]]+\]|\[slug\]|\[id\]|\$\.tsx?$')


def detect_frameworks(root: Path) -> list[str]:
    found: list[str] = []
    for pkg_path in [root / "package.json", *list(root.glob("apps/*/package.json"))[:8]]:
        if not pkg_path.is_file():
            continue
        try:
            data = json.loads(pkg_path.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError:
            continue
        deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        for dep, label in FRAMEWORK_DEPS.items():
            if dep in deps and label not in found:
                found.append(label)
    if (root / "mint.json").is_file() or (root / "docs.json").is_file():
        found.append("Mintlify")
    if (root / "hugo.toml").is_file() or (root / "config.toml").is_file():
        found.append("Hugo")
    return found or ["Unknown/Static"]


def _walk_files(root: Path, max_files: int = 4000, skip_extra: set[str] | None = None) -> list[Path]:
    files: list[Path] = []
    skip = SKIP_DIRS | (skip_extra or set())
    stack = [root]
    while stack and len(files) < max_files:
        cur = stack.pop()
        try:
            entries = sorted(cur.iterdir(), key=lambda p: p.name)
        except OSError:
            continue
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name in skip:
                    continue
                stack.append(entry)
            elif entry.is_file():
                files.append(entry)
    return files


def scan_repo(repo_path: str, scan_built_html: bool = True, max_html_files: int = 200) -> dict:
    """Scan a local repository for SEO/GEO configuration, code patterns, and built HTML output."""
    root = Path(repo_path).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Repository path not found: {repo_path}")

    frameworks = detect_frameworks(root)
    # Walk source files first without letting huge build output dirs exhaust the scan budget.
    source_files = _walk_files(root, skip_extra={"dist", "build", "out", "_site"})
    built_files: list[Path] = []
    built_roots: list[Path] = []
    for bdir in ("dist", "build", "out", "_site"):
        bp = root / bdir
        if bp.is_dir():
            built_roots.append(bp)
        for mono_dir in ("apps", "packages"):
            mp = root / mono_dir
            if mp.is_dir():
                for child in sorted(mp.iterdir(), key=lambda p: p.name)[:12]:
                    cb = child / bdir
                    if cb.is_dir() and not cb.is_symlink():
                        built_roots.append(cb)
    for bp in built_roots:
        built_files.extend(_walk_files(bp, max_files=500))
    files = source_files + [
        f for f in built_files
        if f.suffix.lower() in (".html", ".xml") or f.name.lower() in ("robots.txt", "llms.txt", "llms-full.txt", "_headers", "_redirects")
    ]

    robots_files: list[dict] = []
    sitemap_files: list[str] = []
    header_configs: list[str] = []
    llms_files: list[dict] = []
    catchall_routes: list[str] = []
    issues: list[dict] = []
    built_html_candidates: list[Path] = []

    source_set = set(source_files)
    robots_texts: list[str] = []
    sitemap_loc_paths: set[str] = set()
    for f in files:
        rel = str(f.relative_to(root))
        name_l = f.name.lower()

        if name_l == "robots.txt":
            txt = f.read_text(encoding="utf-8", errors="replace")
            robots_texts.append(txt)
            analysis = analyze_robots_text(txt)
            robots_files.append({"path": rel, "analysis": analysis})
            for iss in analysis["issues"]:
                issues.append({**iss, "file": rel})
        elif name_l in ("robots.ts", "robots.js", "robots.mjs"):
            robots_files.append({"path": rel, "analysis": {"note": "Dynamic robots route; verify rendered output."}})

        if name_l in ("sitemap.xml", "sitemap.ts", "sitemap.js", "sitemap.mjs", "sitemap-index.xml"):
            sitemap_files.append(rel)
            if name_l.endswith(".xml") and f.stat().st_size < 10_000_000:
                sm_txt = f.read_text(encoding="utf-8", errors="replace")
                for loc in re.findall(r"<loc>\s*([^<]+?)\s*</loc>", sm_txt, re.I):
                    lp = urlparse(loc.strip()).path.rstrip("/") or "/"
                    sitemap_loc_paths.add(lp)
                lastmods = re.findall(r"<lastmod>\s*([^<]+?)\s*</lastmod>", sm_txt, re.I)
                if len(lastmods) >= 5:
                    top_ts, top_cnt = Counter(lastmods).most_common(1)[0]
                    if top_cnt / len(lastmods) >= 0.9:
                        issues.append({
                            "severity": "medium",
                            "code": "SITEMAP_BUILD_STAMP_LASTMOD",
                            "file": rel,
                            "message": f"{top_cnt}/{len(lastmods)} URLs in {rel} share identical <lastmod> '{top_ts}'. Derive <lastmod> from substantive content edits or omit it.",
                        })

        if name_l in ("_headers", "_redirects", "vercel.json", "netlify.toml", "wrangler.jsonc", "wrangler.toml", "wrangler.json") or re.match(r"next\.config\.", name_l):
            header_configs.append(rel)
            txt = f.read_text(encoding="utf-8", errors="replace")
            if "x-robots-tag" in txt.lower() and "noindex" in txt.lower():
                issues.append({
                    "severity": "high",
                    "code": "HEADERS_CONTAINS_NOINDEX",
                    "file": rel,
                    "message": f"{rel} sets X-Robots-Tag with noindex; verify it applies only to preview/staging hosts and never production routes.",
                })
            if name_l.startswith("wrangler."):
                active_lines = "\n".join(
                    ln for ln in txt.splitlines()
                    if not ln.lstrip().startswith(("//", "#"))
                )
                if re.search(r"html_handling[\"'\s:=]+(?:drop-trailing-slash|force-trailing-slash)", active_lines, re.I):
                    issues.append({
                        "severity": "medium",
                        "code": "CLOUDFLARE_HTML_HANDLING_REDIRECT_RISK",
                        "file": rel,
                        "message": f"{rel} sets Cloudflare Workers html_handling redirect normalization; verify live .html asset/iframe URLs and trailing slashes do not incur unexpected 307 redirects.",
                    })

        if name_l in ("llms.txt", "llms-full.txt"):
            txt = f.read_text(encoding="utf-8", errors="replace")
            inj_hits = [pat.pattern for pat in PROMPT_INJECTION_PATTERNS if pat.search(txt)]
            llms_files.append({"path": rel, "bytes": len(txt.encode("utf-8", errors="ignore")), "injection_hits": inj_hits})
            if inj_hits:
                issues.append({
                    "severity": "blocker",
                    "code": "LLMSTXT_PROMPT_INJECTION",
                    "file": rel,
                    "message": f"{rel} contains prompt-injection-like text; audit and lock down write access.",
                })

        if CATCHALL_ROUTE_RE.search(rel) and any(seg in f.parts for seg in ("app", "pages", "routes")):
            catchall_routes.append(rel)

        # Source template checks (skip built HTML files so they are audited once by audit_html, never double-counted)
        if f in source_set and f.suffix.lower() in SOURCE_EXTS and f.stat().st_size < 512_000:
            txt = f.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(txt.splitlines(), 1):
                if FAKE_FRESHNESS_RE.search(line):
                    issues.append({
                        "severity": "high",
                        "code": "DYNAMIC_FAKE_FRESHNESS_DATE",
                        "file": f"{rel}:{lineno}",
                        "message": "Template appears to stamp dateModified/lastmod with current runtime date (Dec 2026 QRG Sec. 9.4 demotion trigger).",
                    })
                m_schema = RETIRED_SCHEMA_RE.search(line)
                if m_schema:
                    stype = m_schema.group(1)
                    issues.append({
                        "severity": "info",
                        "code": "SOURCE_RETIRED_SCHEMA",
                        "file": f"{rel}:{lineno}",
                        "message": f"Source template references retired Google rich-result type '{stype}': {RETIRED_GOOGLE_SCHEMA[stype]}",
                    })
                if REL_PREV_NEXT_RE.search(line):
                    issues.append({
                        "severity": "info",
                        "code": "SOURCE_DEPRECATED_REL_PREV_NEXT",
                        "file": f"{rel}:{lineno}",
                        "message": "Template emits deprecated rel=prev/next (ignored by Google since 2019; ensure self-canonicals on paginated pages).",
                    })

        # Collect built HTML files for full deterministic auditing
        if scan_built_html and f.suffix.lower() == ".html":
            if any(part in BUILD_OUTPUT_DIRS for part in f.parts):
                built_html_candidates.append(f)

    # Audit sampled built HTML files + cross-page built checks (duplicate titles, bidirectional hreflang, Disallow+noindex conflict, fragment & body in-link graph)
    from robots_check import evaluate_path, parse_robots_txt
    parsed_robots_groups = [g for rt in robots_texts for g in parse_robots_txt(rt)["groups"]]

    def _rel_to_route(rel_path: str) -> str:
        wp = re.sub(r"^(?:(?:apps|packages)/[^/]+/)?(?:dist|build|out|_site|public)/", "/", rel_path.replace("\\", "/"))
        if wp.endswith("/index.html"):
            wp = wp[: -len("index.html")]
        elif wp.endswith(".html"):
            wp = wp[: -len(".html")]
        return wp.rstrip("/") or "/"

    html_reports: list[dict] = []
    title_map: dict[str, list[str]] = {}
    hreflang_graph: dict[str, set[str]] = {}
    route_ids: dict[str, set[str]] = {}
    route_rel: dict[str, str] = {}
    page_anchors: list[tuple[str, str, list[dict]]] = []
    site_hosts: set[str] = set()

    for hf in built_html_candidates[:max_html_files]:
        rel = str(hf.relative_to(root))
        html = hf.read_text(encoding="utf-8", errors="replace")
        rep = audit_html(html, url=rel, include_link_graph=True)
        elem_ids = rep.pop("_element_ids", set())
        anchors_raw = rep.pop("_anchors", [])
        route = _rel_to_route(rel)
        route_ids[route] = elem_ids
        route_rel[route] = rel
        if rep["canonical"]:
            cp = urlparse(rep["canonical"])
            if cp.netloc:
                site_hosts.add(cp.netloc.lower())
        page_anchors.append((rel, route, anchors_raw))

        html_reports.append({
            "file": rel,
            "route": route,
            "html_bytes": rep["html_bytes"],
            "word_count_raw_html": rep["word_count_raw_html"],
            "title": rep["title"],
            "canonical": rep["canonical"],
            "is_noindex": rep["is_noindex"],
            "jsonld_count": len(rep["jsonld_raw_html"]),
            "issues": rep["issues"],
        })
        if hf.name.lower() == "404.html" and not rep["is_noindex"]:
            issues.append({
                "severity": "low",
                "code": "ERROR_PAGE_MISSING_NOINDEX",
                "file": rel,
                "message": f"Built error page {rel} omits <meta name='robots' content='noindex'>; add noindex to prevent accidental indexing if served with HTTP 200.",
            })
        if rep["title"]:
            title_map.setdefault(rep["title"], []).append(rel)
        if rep["hreflang"] and rep["canonical"]:
            hreflang_graph[rep["canonical"].rstrip("/")] = {h["href"].rstrip("/") for h in rep["hreflang"]}
        if rep["is_noindex"]:
            web_path = re.sub(r"^(?:apps/[^/]+/)?(?:dist|build|out|_site|public)/", "/", rel).replace("/index.html", "/")
            norm_paths = {web_path.rstrip("/") or "/", re.sub(r"\.html$", "", web_path).rstrip("/") or "/"}
            if rep["canonical"]:
                norm_paths.add(urlparse(rep["canonical"]).path.rstrip("/") or "/")
            if sitemap_loc_paths and norm_paths.intersection(sitemap_loc_paths):
                issues.append({
                    "severity": "high",
                    "code": "SITEMAP_NOINDEX_URL",
                    "file": rel,
                    "message": f"Built page {rel} carries noindex but is listed in an XML sitemap (contradictory indexation signals).",
                })
            if parsed_robots_groups and not evaluate_path(parsed_robots_groups, "Googlebot", web_path)["allowed"]:
                issues.append({
                    "severity": "blocker",
                    "code": "ROBOTS_DISALLOW_CONFLICTS_WITH_NOINDEX",
                    "file": rel,
                    "message": f"Built page {rel} ({web_path}) carries noindex while robots.txt disallows Googlebot from crawling it — crawlers cannot see noindex on blocked paths.",
                })
        for iss in rep["issues"]:
            issues.append({**iss, "file": rel})

    # Cross-page offline link graph: exact broken #fragment anchors + body vs chrome in-link counts
    total_inlinks: dict[str, set[str]] = {r: set() for r in route_rel}
    body_inlinks: dict[str, set[str]] = {r: set() for r in route_rel}
    broken_fragments_seen: set[tuple[str, str]] = set()
    for src_rel, src_route, anchors_raw in page_anchors:
        for a in anchors_raw:
            href = a["href"]
            if not href or href.startswith(("mailto:", "tel:", "javascript:", "data:")):
                continue
            parsed_h = urlparse(href)
            if parsed_h.scheme in ("http", "https") and parsed_h.netloc.lower() not in site_hosts:
                continue
            frag = parsed_h.fragment
            if not parsed_h.path and frag:
                tgt_route = src_route
            else:
                raw_p = parsed_h.path
                if not raw_p.startswith("/"):
                    base_dir = src_route.rsplit("/", 1)[0] if "/" in src_route else ""
                    raw_p = f"{base_dir}/{raw_p}"
                raw_p = posixpath.normpath(raw_p)
                tgt_route = re.sub(r"\.html$", "", raw_p).rstrip("/") or "/"

            if tgt_route in route_ids:
                if tgt_route != src_route:
                    total_inlinks.setdefault(tgt_route, set()).add(src_route)
                    if not a["in_chrome"]:
                        body_inlinks.setdefault(tgt_route, set()).add(src_route)
                if frag and not frag.startswith("/"):
                    frag_decoded = unquote(frag)
                    if frag not in route_ids[tgt_route] and frag_decoded not in route_ids[tgt_route] and frag.lower() not in ("top",):
                        fkey = (src_rel, f"{tgt_route}#{frag}")
                        if fkey not in broken_fragments_seen:
                            broken_fragments_seen.add(fkey)
                            issues.append({
                                "severity": "medium",
                                "code": "BROKEN_FRAGMENT_ANCHOR",
                                "file": src_rel,
                                "message": f"Anchor link '{href}' targets #{frag} on {route_rel.get(tgt_route, tgt_route)}, which has no matching id/name attribute.",
                            })

    low_body_inlink_pages: list[dict] = []
    if len(html_reports) >= 10:
        commercial_re = re.compile(r"^/(?:compare|pricing|tools|templates|solutions|integrations|convert)(?:/|$)", re.I)
        for rep_item in html_reports:
            rt = rep_item["route"]
            if rep_item["is_noindex"] or rt == "/" or rt == "/404":
                continue
            b_cnt = len(body_inlinks.get(rt, set()))
            t_cnt = len(total_inlinks.get(rt, set()))
            if b_cnt == 0:
                low_body_inlink_pages.append({"route": rt, "file": rep_item["file"], "total_inlinks": t_cnt, "body_inlinks": b_cnt})
        starved_commercial = [p for p in low_body_inlink_pages if commercial_re.match(p["route"])]
        if starved_commercial:
            sample_routes = ", ".join(p["route"] for p in starved_commercial[:5])
            issues.append({
                "severity": "info",
                "code": "LOW_BODY_CONTEXTUAL_INLINKS",
                "file": starved_commercial[0]["file"],
                "message": f"{len(starved_commercial)} commercial/compare/tool page(s) have 0 body contextual in-links (excluding nav/header/footer): {sample_routes}.",
            })

    for src_norm, targets in hreflang_graph.items():
        for tgt_norm in targets:
            if tgt_norm != src_norm and tgt_norm in hreflang_graph and src_norm not in hreflang_graph[tgt_norm]:
                issues.append({
                    "severity": "high",
                    "code": "HREFLANG_NOT_BIDIRECTIONAL",
                    "file": src_norm,
                    "message": f"One-way hreflang in built HTML: {src_norm} links to {tgt_norm}, which does not link back.",
                })

    for t, paths in title_map.items():
        if len(paths) > 1:
            issues.append({
                "severity": "medium",
                "code": "BUILT_HTML_DUPLICATE_TITLES",
                "file": paths[0],
                "message": f"{len(paths)} built HTML files share identical <title> '{t[:80]}': {', '.join(paths[:4])}",
            })

    if not robots_files:
        issues.append({
            "severity": "low",
            "code": "REPO_NO_ROBOTS_FILE",
            "file": ".",
            "message": "No robots.txt or robots.ts/js route found in repo (verify if generated at CDN/platform edge).",
        })
    if not sitemap_files:
        issues.append({
            "severity": "low",
            "code": "REPO_NO_SITEMAP_FILE",
            "file": ".",
            "message": "No sitemap.xml or sitemap.ts/js route found in repo (verify if generated at build/edge).",
        })

    sev_counts = Counter(i["severity"] for i in issues)

    return {
        "repo": str(root),
        "frameworks": frameworks,
        "files_scanned": len(files),
        "robots_files": robots_files,
        "sitemap_files": sitemap_files,
        "header_and_redirect_configs": header_configs,
        "llms_files": llms_files,
        "catchall_routes": catchall_routes[:20],
        "built_html_audited": len(html_reports),
        "built_html_total_found": len(built_html_candidates),
        "link_graph": {
            "routes_indexed": len(route_rel),
            "zero_body_inlink_count": len(low_body_inlink_pages),
            "zero_body_inlink_sample": low_body_inlink_pages[:20],
        },
        "built_html_reports": html_reports,
        "issues": issues,
        "summary": {
            "total_issues": len(issues),
            "by_severity": dict(sev_counts),
        },
    }
