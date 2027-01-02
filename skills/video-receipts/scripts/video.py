#!/usr/bin/env python3
"""Zero-dependency CLI engine for video-receipts.

Run with: python3 -I -S -B <skill-dir>/scripts/video.py <subcommand> ...
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from typing import Any

# Required under `python3 -I` (isolated mode omits script directory from sys.path).
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from cmd_lint import run_lint_cmd
from ledger_report import VALID_PROFILES, run_check, run_diff, run_report
from media_probe import run_capabilities, run_probe
from render_verify import run_contact_sheet, run_verify
from subs_lint import run_lint_subs
from timeline_check import run_chapters, run_plan_check

PROFILE_CHOICES = sorted(VALID_PROFILES)


def _emit(result: dict[str, Any], out_path: str | None, summary: bool) -> None:
    if out_path:
        parent = os.path.dirname(os.path.abspath(out_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2, ensure_ascii=False)
            fh.write("\n")

    if not summary:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    status = result.get("status", "OK")
    counts = result.get("counts")
    if counts:
        print(f"STATUS={status} blockers={counts.get('blocker', 0)} high={counts.get('high', 0)} medium={counts.get('medium', 0)} low={counts.get('low', 0)}")
    else:
        print(f"STATUS={status}")
    if result.get("media_stop") is True:
        print("MEDIA_STOP=YES")
    for f in (result.get("findings") or [])[:15]:
        print(f"  [{f.get('severity', 'info').upper()}] {f.get('code')}: {f.get('detail')}")
    for e in (result.get("errors") or [])[:15]:
        print(f"  [ERROR] {e.get('code')}: {e.get('detail')}")
    if out_path:
        print(f"WROTE={out_path}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="video.py", description="Deterministic video verification & receipt CLI.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cap = sub.add_parser("capabilities", help="Probe local ffmpeg/ffprobe filters, encoders, and optional tools")
    p_cap.add_argument("--summary", action="store_true")
    p_cap.add_argument("--out")

    p_probe = sub.add_parser("probe", help="Hardened pre-flight media probe (VFR, color, audio hygiene, metadata injection)")
    p_probe.add_argument("files", nargs="+")
    p_probe.add_argument("--no-audio", action="store_true")
    p_probe.add_argument("--no-packets", action="store_true")
    p_probe.add_argument("--summary", action="store_true")
    p_probe.add_argument("--out")

    p_plan = sub.add_parser("plan-check", help="Validate edit_plan.json, FCPXML, XMEML, or OTIO timeline")
    p_plan.add_argument("plan")
    p_plan.add_argument("--summary", action="store_true")
    p_plan.add_argument("--out")

    p_subs = sub.add_parser("lint-subs", help="Lint SRT/WebVTT/ASS subtitles (CPS, gaps, WCAG contrast, safe zones, i18n, cmap)")
    p_subs.add_argument("subtitle")
    p_subs.add_argument("--profile", default="youtube-long", choices=PROFILE_CHOICES)
    p_subs.add_argument("--lang", default="en")
    p_subs.add_argument("--fps", default="30")
    p_subs.add_argument("--cuts", help="Comma-separated cut timestamps in seconds")
    p_subs.add_argument("--fontsdir", help="Directory of .ttf/.otf fonts for OpenType cmap tofu check")
    p_subs.add_argument("--strict-cps", action="store_true")
    p_subs.add_argument("--summary", action="store_true")
    p_subs.add_argument("--out")

    p_cmd = sub.add_parser("lint-cmd", help="Static preflight linter for raw FFmpeg commands/filtergraphs")
    g_cmd = p_cmd.add_mutually_exclusive_group(required=True)
    g_cmd.add_argument("--cmd", dest="cmd_text", help="FFmpeg command string")
    g_cmd.add_argument("--file", help="Path to shell/script file containing FFmpeg command(s)")
    p_cmd.add_argument("--summary", action="store_true")
    p_cmd.add_argument("--out")

    p_ver = sub.add_parser("verify", help="Post-render deterministic QC verification")
    p_ver.add_argument("media")
    p_ver.add_argument("--profile", default="youtube-long", choices=PROFILE_CHOICES)
    p_ver.add_argument("--reference", help="Optional pristine reference video for SSIM/PSNR")
    p_ver.add_argument("--check-flash", action="store_true", help="Run raw-RGB WCAG 2.2 SC 2.3.1 flash triage")
    p_ver.add_argument("--allow-hdr", action="store_true")
    p_ver.add_argument("--allow-no-audio", action="store_true")
    p_ver.add_argument("--allow-srgb-review", action="store_true")
    p_ver.add_argument("--summary", action="store_true")
    p_ver.add_argument("--out")

    p_cs = sub.add_parser("contact-sheet", help="Generate timecoded visual QA contact sheet with safe-zone overlay")
    p_cs.add_argument("media")
    p_cs.add_argument("--profile", default="youtube-long", choices=PROFILE_CHOICES)
    p_cs.add_argument("--timestamps", help="Comma-separated priority timestamps in seconds")
    p_cs.add_argument("--cols", type=int)
    p_cs.add_argument("--rows", type=int)
    p_cs.add_argument("--out", required=True)
    p_cs.add_argument("--summary", action="store_true")

    p_ch = sub.add_parser("chapters", help="Compile post-xfade YouTube chapters from edit_plan.json")
    p_ch.add_argument("plan")
    p_ch.add_argument("--max-bytes", type=int, default=5000)
    p_ch.add_argument("--summary", action="store_true")
    p_ch.add_argument("--out")

    p_diff = sub.add_parser("diff", help="Compare before/after JSON receipts for resolved vs new regressions")
    p_diff.add_argument("before")
    p_diff.add_argument("after")
    p_diff.add_argument("--summary", action="store_true")
    p_diff.add_argument("--out")

    p_chk = sub.add_parser("check", help="Validate <work-dir>/ledger.txt")
    p_chk.add_argument("work_dir")
    p_chk.add_argument("--summary", action="store_true")

    p_rep = sub.add_parser("report", help="Render <work-dir>/REPORT.md and JCS hash-chained receipt.json")
    p_rep.add_argument("work_dir")
    p_rep.add_argument("--summary", action="store_true")

    args = parser.parse_args(argv)

    if args.cmd == "capabilities":
        res = run_capabilities()
        if args.summary:
            if args.out:
                parent = os.path.dirname(os.path.abspath(args.out))
                if parent:
                    os.makedirs(parent, exist_ok=True)
                with open(args.out, "w", encoding="utf-8") as fh:
                    json.dump(res, fh, indent=2, ensure_ascii=False)
                    fh.write("\n")
            print(f"ffmpeg={res['ffmpeg_version'] or 'MISSING'} zscale={res['filters'].get('zscale')} ass={res['filters'].get('ass')} ebur128={res['filters'].get('ebur128')} libplacebo={res['filters'].get('libplacebo')} c2patool={res['optional_tools'].get('c2patool')}")
            if args.out:
                print(f"WROTE={args.out}")
        else:
            _emit(res, args.out, False)
        return 0 if res["ffmpeg_path"] else 2

    if args.cmd == "probe":
        res = run_probe(args.files, check_audio=not args.no_audio, check_packets=not args.no_packets)
        _emit(res, args.out, args.summary)
        return 2 if res.get("status") == "COULD_NOT_LOOK" else 0

    if args.cmd == "plan-check":
        res = run_plan_check(args.plan)
        _emit(res, args.out, args.summary)
        return 0

    if args.cmd == "lint-subs":
        cuts = [float(x) for x in args.cuts.split(",") if x.strip()] if args.cuts else None
        res = run_lint_subs(args.subtitle, profile=args.profile, lang=args.lang, fps=args.fps, cuts=cuts, fontsdir=args.fontsdir, strict_cps=args.strict_cps)
        _emit(res, args.out, args.summary)
        return 0

    if args.cmd == "lint-cmd":
        if args.cmd_text is not None:
            text = args.cmd_text
        else:
            if not args.file or not os.path.isfile(args.file):
                res = {"status": "BLOCKED", "findings": [{"code": "FILE_NOT_FOUND", "severity": "blocker", "detail": str(args.file)}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
                _emit(res, args.out, args.summary)
                return 0
            with open(args.file, "r", encoding="utf-8") as fh:
                text = fh.read()
        res = run_lint_cmd(text)
        _emit(res, args.out, args.summary)
        return 0

    if args.cmd == "verify":
        res = run_verify(
            args.media, profile=args.profile, reference=args.reference,
            check_flash=args.check_flash, allow_hdr=args.allow_hdr,
            allow_no_audio=args.allow_no_audio, allow_srgb_review=args.allow_srgb_review,
        )
        _emit(res, args.out, args.summary)
        return 2 if res.get("status") == "COULD_NOT_LOOK" else 0

    if args.cmd == "contact-sheet":
        if (args.cols is not None and not (1 <= args.cols <= 12)) or (args.rows is not None and not (1 <= args.rows <= 12)):
            res = {"status": "BLOCKED", "reason": f"cols/rows must be in 1..12, got {args.cols}x{args.rows}"}
            print(json.dumps(res, indent=2, ensure_ascii=False))
            return 1
        ts = [float(x) for x in args.timestamps.split(",") if x.strip()] if args.timestamps else None
        res = run_contact_sheet(args.media, args.out, profile=args.profile, timestamps=ts, cols=args.cols, rows=args.rows)
        if args.summary:
            print(f"STATUS={res.get('status')} layout={res.get('layout')} out={res.get('out_path')}")
        else:
            print(json.dumps(res, indent=2, ensure_ascii=False))
        return 2 if res.get("status") == "COULD_NOT_LOOK" else (0 if res.get("status") == "OK" else 1)

    if args.cmd == "chapters":
        res = run_chapters(args.plan, max_bytes=args.max_bytes)
        _emit(res, args.out, args.summary)
        return 0

    if args.cmd == "diff":
        res = run_diff(args.before, args.after)
        _emit(res, args.out, args.summary)
        return 0

    if args.cmd == "check":
        res = run_check(args.work_dir)
        if args.summary:
            print(f"{res['status']} decision={res.get('decision')} blockers={res.get('blocker_count', 0)}")
            for e in res.get("errors") or []:
                print(f"  [ERROR] {e['code']}: {e['detail']}")
        else:
            print(res["status"])
            for e in res.get("errors") or []:
                print(f"  {e['code']}: {e['detail']}")
        return 0 if res["status"] == "PASS" else 1

    if args.cmd == "report":
        res = run_report(args.work_dir)
        _emit(res, None, args.summary)
        return 0 if res["status"] == "OK" else 1

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
