#!/usr/bin/env python3
"""Deterministic author-time validator for skills/frontend-receipts/data/*.

Verifies every row mathematically with zero third-party dependencies:
- JSONL/TSV schema completeness and uniqueness
- OKLCH -> linear sRGB gamut checks + WCAG 2.2 AA (0.04045 cutoff) + APCA 0.0.98G-4g contrast
- Machado 2009 (protan/deutan) + Brettel 1997 (tritan) CVD separation on dataviz palettes
- Google Fonts CSS2 URL syntax, sorted axes, and catalog membership
- Cross-index consistency and total byte budget
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "skills" / "frontend-receipts" / "data"

OKLCH_RE = re.compile(
    r"^oklch\(\s*([0-9]*\.?[0-9]+)(%?)\s+([0-9]*\.?[0-9]+)\s+([0-9]*\.?[0-9]+)(?:deg)?(?:\s*/\s*([0-9]*\.?[0-9]+%?))?\s*\)$",
    re.I,
)
HEX_RE = re.compile(r"^#([0-9a-fA-F]{6})$")


def parse_hex(h: str) -> tuple[float, float, float]:
    m = HEX_RE.match(h.strip())
    if not m:
        raise ValueError(f"invalid hex: {h}")
    v = m.group(1)
    return int(v[0:2], 16) / 255.0, int(v[2:4], 16) / 255.0, int(v[4:6], 16) / 255.0


def linearize_srgb_wcag(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def oklch_to_srgb(L: float, C: float, H_deg: float) -> tuple[float, float, float, bool]:
    rad = math.radians(H_deg)
    a = C * math.cos(rad)
    b = C * math.sin(rad)

    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l = l_ ** 3
    m = m_ ** 3
    s = s_ ** 3

    r_lin = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g_lin = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_lin = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s

    in_gamut = min(r_lin, g_lin, b_lin) >= -0.002 and max(r_lin, g_lin, b_lin) <= 1.002

    def gamma(x: float) -> float:
        x = max(0.0, min(1.0, x))
        return 12.92 * x if x <= 0.0031308 else 1.055 * (x ** (1.0 / 2.4)) - 0.055

    return gamma(r_lin), gamma(g_lin), gamma(b_lin), in_gamut


def parse_color(val: str) -> tuple[float, float, float, bool]:
    val = val.strip()
    if val.startswith("#"):
        r, g, b = parse_hex(val)
        return r, g, b, True
    m = OKLCH_RE.match(val)
    if not m:
        raise ValueError(f"unsupported color syntax: {val}")
    L = float(m.group(1))
    if m.group(2) == "%":
        L /= 100.0
    C = float(m.group(3))
    H = float(m.group(4))
    return oklch_to_srgb(L, C, H)


def wcag_contrast(fg: str, bg: str) -> float:
    fr, fg_, fb, _ = parse_color(fg)
    br, bg_, bb, _ = parse_color(bg)
    yf = 0.2126 * linearize_srgb_wcag(fr) + 0.7152 * linearize_srgb_wcag(fg_) + 0.0722 * linearize_srgb_wcag(fb)
    yb = 0.2126 * linearize_srgb_wcag(br) + 0.7152 * linearize_srgb_wcag(bg_) + 0.0722 * linearize_srgb_wcag(bb)
    hi, lo = (yf, yb) if yf >= yb else (yb, yf)
    return (hi + 0.05) / (lo + 0.05)


def apca_lc(fg: str, bg: str) -> float:
    """APCA-W3 0.0.98G-4g perceptual lightness contrast."""
    fr, fg_, fb, _ = parse_color(fg)
    br, bg_, bb, _ = parse_color(bg)

    def y_apca(r: float, g: float, b: float) -> float:
        y = 0.2126729 * (r ** 2.4) + 0.7151522 * (g ** 2.4) + 0.0721750 * (b ** 2.4)
        return y + (0.022 - y) ** 1.414 if y < 0.022 else y

    yt = y_apca(fr, fg_, fb)
    yb = y_apca(br, bg_, bb)
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        sapc = (yb ** 0.56 - yt ** 0.57) * 1.14
        return 0.0 if sapc < 0.1 else (sapc - 0.027) * 100.0
    sapc = (yb ** 0.65 - yt ** 0.62) * 1.14
    return 0.0 if sapc > -0.1 else (sapc + 0.027) * 100.0


# Machado 2009 severity=1.0 matrices (applied in linear RGB)
MACHADO_PROTAN = (
    (0.152286, 1.052583, -0.204868),
    (0.114503, 0.786281, 0.099216),
    (-0.003882, -0.048116, 1.051998),
)
MACHADO_DEUTAN = (
    (0.367322, 0.860646, -0.227968),
    (0.280085, 0.672501, 0.047413),
    (-0.011820, 0.042940, 0.968881),
)
# Brettel 1997 two-half-plane tritanopia in linear sRGB (separated by L - M = 0 in HPE LMS)
BRETTEL_TRITAN_SEP = (0.15862, -0.11838, -0.04020)
BRETTEL_TRITAN_A = (
    (1.000000, 0.127399, -0.127399),
    (0.000000, 0.873909, 0.126091),
    (0.000000, 0.873909, 0.126091),
)
BRETTEL_TRITAN_B = (
    (0.922054, 0.185587, -0.107640),
    (0.077146, 0.816319, 0.106535),
    (-0.534684, 1.273056, 0.261627),
)


def _mat_vec(m: tuple[tuple[float, float, float], ...], v: tuple[float, float, float]) -> tuple[float, float, float]:
    return tuple(max(0.0, min(1.0, row[0] * v[0] + row[1] * v[1] + row[2] * v[2])) for row in m)  # type: ignore[return-value]


def srgb_to_oklab_from_lin(r: float, g: float, b: float) -> tuple[float, float, float]:
    l = math.cbrt(max(0.0, 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b))
    m = math.cbrt(max(0.0, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b))
    s = math.cbrt(max(0.0, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def oklab_dist(c1: tuple[float, float, float], c2: tuple[float, float, float]) -> float:
    return math.sqrt((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2)


def simulate_cvd_lin(col: str, mode: str) -> tuple[float, float, float]:
    r, g, b, _ = parse_color(col)
    lin = (linearize_srgb_wcag(r), linearize_srgb_wcag(g), linearize_srgb_wcag(b))
    if mode == "normal":
        return lin
    if mode == "protan":
        return _mat_vec(MACHADO_PROTAN, lin)
    if mode == "deutan":
        return _mat_vec(MACHADO_DEUTAN, lin)
    if mode == "tritan":
        sep = BRETTEL_TRITAN_SEP[0] * lin[0] + BRETTEL_TRITAN_SEP[1] * lin[1] + BRETTEL_TRITAN_SEP[2] * lin[2]
        return _mat_vec(BRETTEL_TRITAN_A if sep >= 0.0 else BRETTEL_TRITAN_B, lin)
    raise ValueError(mode)


def validate_google_font_url(url: str, catalog: dict[str, str]) -> list[str]:
    errs: list[str] = []
    if not url:
        return errs
    p = urlparse(url)
    if p.scheme != "https" or p.netloc != "fonts.googleapis.com" or p.path != "/css2":
        return [f"non-CSS2 URL: {url}"]
    qs = parse_qs(p.query, keep_blank_values=True)
    fams = qs.get("family", [])
    if not fams:
        return [f"missing family= param: {url}"]
    disp = qs.get("display", [])
    if disp and disp[0] not in {"auto", "block", "swap", "fallback", "optional"}:
        errs.append(f"invalid display= value: {disp[0]}")
    for fam_spec in fams:
        if "|" in fam_spec:
            errs.append(f"v1 pipe syntax in family=: {fam_spec}")
            continue
        fam, _, spec = fam_spec.partition(":")
        if fam not in catalog:
            errs.append(f"family '{fam}' not in google-fonts-catalog.tsv")
        if spec:
            axes_str, _, vals = spec.partition("@")
            axes = [a for a in axes_str.split(",") if a]
            if axes != sorted(axes):
                errs.append(f"axes not sorted alphabetically in {fam_spec}")
            if not vals:
                errs.append(f"missing axis values in {fam_spec}")
    return errs


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for i, line in enumerate(path.read_text("utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise ValueError(f"{path.name}:{i}: invalid JSON: {e}") from e
    return rows


def main() -> int:
    errors: list[str] = []
    if not DATA_DIR.is_dir():
        print(f"FAIL missing {DATA_DIR}")
        return 1

    # 1. Google Fonts catalog
    cat_path = DATA_DIR / "google-fonts-catalog.tsv"
    catalog: dict[str, str] = {}
    for i, line in enumerate(cat_path.read_text("utf-8").splitlines(), 1):
        if i == 1 and line.startswith("family\t"):
            continue
        parts = line.split("\t")
        if len(parts) < 2:
            errors.append(f"google-fonts-catalog.tsv:{i}: malformed row")
            continue
        catalog[parts[0]] = parts[1]
    if len(catalog) < 1000:
        errors.append(f"google-fonts-catalog.tsv too small: {len(catalog)}")

    # 2. Fonts index
    fonts = load_jsonl(DATA_DIR / "fonts.jsonl")
    seen_fonts: set[str] = set()
    for r in fonts:
        fid = r["id"]
        if fid in seen_fonts:
            errors.append(f"fonts.jsonl: duplicate id {fid}")
        seen_fonts.add(fid)
        for req in ("family", "cls", "roles", "modes", "xh", "sc", "ap", "tnum", "pop", "css_url", "fallback"):
            if req not in r:
                errors.append(f"fonts.jsonl:{fid}: missing {req}")
        if r.get("css_url") and "fonts.googleapis.com" in r["css_url"]:
            for e in validate_google_font_url(r["css_url"], catalog):
                errors.append(f"fonts.jsonl:{fid}: {e}")

    # 3. Palettes index (OKLCH gamut + WCAG 2.2 AA + APCA 0.0.98G-4g!)
    palettes = load_jsonl(DATA_DIR / "palettes.jsonl")
    seen_pal: set[str] = set()
    for r in palettes:
        pid = r["id"]
        if pid in seen_pal:
            errors.append(f"palettes.jsonl: duplicate id {pid}")
        seen_pal.add(pid)
        for theme_key in ("light", "dark"):
            t = r.get(theme_key)
            if not t:
                continue
            for tok, val in t.items():
                try:
                    _, _, _, ok = parse_color(val)
                    if not ok:
                        errors.append(f"palettes.jsonl:{pid}.{theme_key}.{tok}: out of sRGB gamut ({val})")
                except Exception as exc:
                    errors.append(f"palettes.jsonl:{pid}.{theme_key}.{tok}: {exc}")
            # Body ink on canvas and surface: WCAG >= 4.5 AND |APCA| >= 75
            for bg_key in ("bg", "surface"):
                cr = wcag_contrast(t["ink"], t[bg_key])
                lc = abs(apca_lc(t["ink"], t[bg_key]))
                if cr < 4.5 or lc < 75.0:
                    errors.append(f"palettes.jsonl:{pid}.{theme_key}: ink on {bg_key} CR={cr:.2f} |Lc|={lc:.1f}")
            # Muted ink on bg, surface, AND subtle: WCAG >= 4.5 AND |APCA| >= 60
            for bg_key in ("bg", "surface", "subtle"):
                cr_m = wcag_contrast(t["muted"], t[bg_key])
                lc_m = abs(apca_lc(t["muted"], t[bg_key]))
                if cr_m < 4.5 or lc_m < 60.0:
                    errors.append(f"palettes.jsonl:{pid}.{theme_key}: muted on {bg_key} CR={cr_m:.2f} |Lc|={lc_m:.1f}")
            # Control border (WCAG 1.4.11): >= 3.0 on bg and surface (derived via _query_design._compute_border_control)
            sys.dont_write_bytecode = True
            scripts_str = str(ROOT / "skills" / "frontend-receipts" / "scripts")
            if scripts_str not in sys.path:
                sys.path.insert(0, scripts_str)
            from _query_design import _compute_border_control
            bctrl = _compute_border_control(t, dark=(theme_key == "dark"))
            _, _, _, ok_bc = parse_color(bctrl)
            if not ok_bc:
                errors.append(f"palettes.jsonl:{pid}.{theme_key}.bctrl: out of sRGB gamut ({bctrl})")
            for bg_key in ("bg", "surface"):
                cr_bc = wcag_contrast(bctrl, t[bg_key])
                if cr_bc < 3.0:
                    errors.append(f"palettes.jsonl:{pid}.{theme_key}: bctrl on {bg_key} CR={cr_bc:.2f} < 3.0")
            # Default status tokens emitted by _query_design.py: in-gamut sRGB + WCAG >= 4.5 + |APCA| >= 60
            default_status = (
                {"success": "oklch(0.46 0.12 152)", "warning": "oklch(0.49 0.11 68)", "danger": "oklch(0.49 0.18 25)", "info": "oklch(0.47 0.12 245)"}
                if theme_key == "light"
                else {"success": "oklch(0.82 0.14 152)", "warning": "oklch(0.84 0.13 75)", "danger": "oklch(0.82 0.1 24)", "info": "oklch(0.82 0.095 245)"}
            )
            for st_key, st_def in default_status.items():
                st_val = t.get(st_key, st_def)
                _, _, _, ok = parse_color(st_val)
                if not ok:
                    errors.append(f"palettes.jsonl:{pid}.{theme_key}.{st_key}: out of sRGB gamut ({st_val})")
                for bg_key in ("bg", "surface", "subtle"):
                    cr_s = wcag_contrast(st_val, t[bg_key])
                    lc_s = abs(apca_lc(st_val, t[bg_key]))
                    if cr_s < 4.5 or lc_s < 60.0:
                        errors.append(f"palettes.jsonl:{pid}.{theme_key}.{st_key} on {bg_key}: CR={cr_s:.2f} |Lc|={lc_s:.1f}")
            # Accent button (on_accent on accent): WCAG >= 4.5 AND |APCA| >= 60
            cr_a = wcag_contrast(t["on_accent"], t["accent"])
            lc_a = abs(apca_lc(t["on_accent"], t["accent"]))
            if cr_a < 4.5 or lc_a < 60.0:
                errors.append(f"palettes.jsonl:{pid}.{theme_key}: on_accent on accent CR={cr_a:.2f} |Lc|={lc_a:.1f}")
            # Accent graphical contrast on bg: WCAG >= 3.0
            cr_ab = wcag_contrast(t["accent"], t["bg"])
            if cr_ab < 3.0:
                errors.append(f"palettes.jsonl:{pid}.{theme_key}: accent on bg CR={cr_ab:.2f} < 3.0")

    # 4. Layouts index
    layouts = load_jsonl(DATA_DIR / "layouts.jsonl")
    seen_lay: set[str] = set()
    for r in layouts:
        lid = r["id"]
        if lid in seen_lay:
            errors.append(f"layouts.jsonl: duplicate id {lid}")
        seen_lay.add(lid)
        for req in ("name", "modes", "arch", "tracks", "zones", "c390", "pop"):
            if req not in r:
                errors.append(f"layouts.jsonl:{lid}: missing {req}")

    # 5. Surfaces & Motion index
    sm = load_jsonl(DATA_DIR / "surfaces-motion.jsonl")
    seen_sm: set[str] = set()
    for r in sm:
        sid = r["id"]
        if sid in seen_sm:
            errors.append(f"surfaces-motion.jsonl: duplicate id {sid}")
        seen_sm.add(sid)

    # 6. Icons index
    icons = load_jsonl(DATA_DIR / "icons.jsonl")
    fam_ids = {r["id"] for r in icons if r.get("kind") == "family"}
    concepts = [r for r in icons if r.get("kind") == "concept"]
    if len(fam_ids) < 8 or len(concepts) < 120:
        errors.append(f"icons.jsonl coverage too small: families={len(fam_ids)}, concepts={len(concepts)}")

    # 7. Data-Viz index (WCAG 3:1 on canvas & subtle + CVD separation + chrome/delta APCA)
    dv = load_jsonl(DATA_DIR / "dataviz.jsonl")
    cat_palettes = [r for r in dv if r.get("kind") == "palette" and r.get("scale") == "categorical"]
    for cp in cat_palettes:
        for theme_key, bg_hexes in (("light", ("#FFFFFF", "#F4F6F8")), ("dark", ("#101317", "#1A1C22"))):
            cols = cp[theme_key]
            for idx, c in enumerate(cols):
                for bg_hex in bg_hexes:
                    cr = wcag_contrast(c, bg_hex)
                    if cr < 3.0:
                        errors.append(f"dataviz.jsonl:{cp['id']}.{theme_key}[{idx}] ({c}) on {bg_hex} CR={cr:.2f} < 3.0")
            # Pairwise OKLab separation across normal + protan + deutan + tritan
            for mode in ("normal", "protan", "deutan", "tritan"):
                labs = [srgb_to_oklab_from_lin(*simulate_cvd_lin(c, mode)) for c in cols]
                min_d = min(oklab_dist(labs[i], labs[j]) for i in range(len(labs)) for j in range(i + 1, len(labs)))
                if min_d < 0.055:
                    errors.append(f"dataviz.jsonl:{cp['id']}.{theme_key} {mode} min OKLab dist={min_d:.4f} < 0.055")
    for ch in (r for r in dv if r.get("kind") == "chrome"):
        for theme_key in ("light", "dark"):
            surf = ch[theme_key]["surface"]
            for dk, dv_col in (ch.get("delta", {}).get(theme_key) or {}).items():
                cr = wcag_contrast(dv_col, surf)
                lc = abs(apca_lc(dv_col, surf))
                if cr < 4.5 or lc < 60.0:
                    errors.append(f"dataviz.jsonl:{ch['id']}.delta.{theme_key}.{dk} ({dv_col}) on {surf} CR={cr:.2f} |Lc|={lc:.1f}")

    total_bytes = sum(p.stat().st_size for p in DATA_DIR.glob("*") if p.is_file())
    if total_bytes > 160_000:
        errors.append(f"data/ total bytes {total_bytes} > 160,000 budget")

    if errors:
        for e in errors[:40]:
            print(f"FAIL {e}")
        print(f"Total errors: {len(errors)}")
        return 1

    print(
        f"OK: catalog={len(catalog)} fonts={len(fonts)} palettes={len(palettes)} "
        f"layouts={len(layouts)} surfaces_motion={len(sm)} icon_families={len(fam_ids)} "
        f"icon_concepts={len(concepts)} dataviz_rows={len(dv)} total_bytes={total_bytes}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
