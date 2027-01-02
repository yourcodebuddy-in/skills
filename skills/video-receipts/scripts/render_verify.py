"""Post-render deterministic video QC verifier and timecoded contact-sheet generator."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from typing import Any

from media_probe import parse_frac, run_probe
from security_text import (
    check_jxl_magic,
    ffmpeg_post_output_log,
    lint_untrusted_text,
    local_ffmpeg_input_path,
    safe_ffmpeg_input_flags,
)

# Profile delivery budgets: target LUFS, audit tol LU, max TP dBTP, max dur s, max MB, LRA min/max, autoplay/static/vertical
PROFILE_RULES: dict[str, dict[str, Any]] = {
    "youtube-long":     {"lufs": -14.0, "tol": 1.5, "max_tp": -1.0, "lra": (3.0, 18.0), "max_dur": 43200, "max_mb": 262144, "autoplay_feed": False, "static_ok": False, "vertical": False, "landscape": True},
    "vertical-short":   {"lufs": -14.0, "tol": 1.5, "max_tp": -1.0, "lra": (2.0, 12.0), "max_dur": 180,   "max_mb": 4096,   "autoplay_feed": True,  "static_ok": False, "vertical": True,  "landscape": False, "ig_reels_mb": 300},
    "saas-demo":        {"lufs": -14.0, "tol": 1.5, "max_tp": -1.0, "lra": (2.0, 15.0), "max_dur": 3600,  "max_mb": 4096,   "autoplay_feed": False, "static_ok": True,  "vertical": False, "landscape": True},
    "motion-explainer": {"lufs": -14.0, "tol": 1.5, "max_tp": -1.0, "lra": (2.0, 15.0), "max_dur": 600,   "max_mb": 1024,   "autoplay_feed": False, "static_ok": False, "vertical": False, "landscape": True},
    "vlog-montage":     {"lufs": -14.0, "tol": 1.5, "max_tp": -1.0, "lra": (3.0, 18.0), "max_dur": 3600,  "max_mb": 8192,   "autoplay_feed": False, "static_ok": False, "vertical": False, "landscape": True},
    "paid-ad-ugc":      {"lufs": -14.0, "tol": 1.5, "max_tp": -1.0, "lra": (2.0, 12.0), "max_dur": 180,   "max_mb": 500,    "autoplay_feed": True,  "static_ok": False, "vertical": True,  "landscape": False},
    "podcast-audio":    {"lufs": -16.0, "tol": 1.5, "max_tp": -1.0, "lra": (2.0, 12.0), "max_dur": 43200, "max_mb": 8192,   "autoplay_feed": False, "static_ok": True,  "vertical": False, "landscape": False},
}

_ALPHA_PIX_FMTS = {"yuva420p", "yuva422p", "yuva444p", "yuva444p10le", "yuva444p12le", "rgba", "argb", "bgra", "abgr", "gbrap", "gbrap10le"}
_HDR_PIX_FMTS = {"yuv420p10le", "yuv420p12le", "p010le", "yuv422p10le", "yuv444p10le"}


def _run(argv: list[str], timeout: int = 180) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(argv, 124, stdout="", stderr=f"Command timed out after {timeout}s: {exc}")


def _display_dims(v: dict[str, Any]) -> tuple[int, int]:
    vw, vh = int(v.get("width") or 0), int(v.get("height") or 0)
    rot = abs(round(float(v.get("rotation_deg") or 0.0))) % 180
    return (vh, vw) if rot == 90 else (vw, vh)


def _probe_frame_luma(ffmpeg: str, ff_in: str, ts: float) -> dict[str, float]:
    """Read 8-bit normalized YMIN/YAVG/YMAX (0..255) of a single decoded frame via signalstats."""
    res = _run([
        ffmpeg, "-nostdin", "-hide_banner", "-v", "info",
        *safe_ffmpeg_input_flags(False),
        "-ss", f"{max(0.0, ts):.3f}", "-i", ff_in, "-map", "0:V:0", "-map_metadata", "-1",
        "-frames:v", "1", "-vf", "format=gray,signalstats,metadata=print", "-f", "null", "-",
    ], timeout=30)
    if res.returncode != 0:
        return {}
    log = ffmpeg_post_output_log((res.stderr or "") + "\n" + (res.stdout or ""))
    out: dict[str, float] = {}
    for key in ("YMIN", "YAVG", "YMAX"):
        m = re.findall(rf"^\[(?:Parsed_)?metadata(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*lavfi\.signalstats\.{key}=([+-]?\d+(?:\.\d+)?)", log, re.M)
        if m:
            out[key] = float(m[-1])
    return out


def _probe_span_audio_mean_db(ffmpeg: str, ff_in: str, start_s: float, dur_s: float) -> float | None:
    """Measure mean audio volume (dBFS) specifically during a frozen video span."""
    if dur_s <= 0.05:
        return None
    res = _run([
        ffmpeg, "-nostdin", "-hide_banner", "-nostats",
        *safe_ffmpeg_input_flags(False),
        "-ss", f"{max(0.0, start_s):.3f}", "-t", f"{dur_s:.3f}",
        "-i", ff_in, "-vn", "-map", "0:a:0", "-map_metadata", "-1",
        "-af", "volumedetect", "-f", "null", "-",
    ], timeout=30)
    if res.returncode != 0:
        return None
    log = ffmpeg_post_output_log((res.stderr or "") + "\n" + (res.stdout or ""))
    m = re.findall(r"^\[(?:Parsed_)?volumedetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*mean_volume:\s*([+-]?\d+(?:\.\d+)?|-?inf)\s+dB", log, re.M)
    if not m:
        return None
    try:
        return float(m[-1])
    except ValueError:
        return None


def _check_wcag_flashes(ffmpeg: str, path: str, source_fps: float | None = None, max_seconds: float = 300.0) -> dict[str, Any]:
    """Zero-dep streamed raw RGB24 pipe triage at native FPS (clamped 12..60 fps) for WCAG 2.2 SC 2.3.1."""
    fps_sample = float(source_fps) if (source_fps and math.isfinite(source_fps) and source_fps > 0) else 30.0
    fps_sample = max(12.0, min(60.0, fps_sample))
    w, h = 32, 18
    max_frames = int(math.ceil(fps_sample * max_seconds))
    cmd = [
        ffmpeg, "-nostdin", "-hide_banner", "-v", "error",
        *safe_ffmpeg_input_flags(False),
        "-t", f"{max_seconds:.1f}",
        "-i", local_ffmpeg_input_path(path), "-map", "0:V:0", "-map_metadata", "-1",
        "-vf", f"fps={fps_sample:.6f},scale={w}:{h}",
        "-frames:v", str(max_frames),
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
    ]
    frame_bytes = w * h * 3
    # Precompute sRGB -> linear LUT (post-May 2021 WCAG cutoff 0.04045)
    lut = [(i / 255.0) / 12.92 if (i / 255.0) <= 0.04045 else (((i / 255.0) + 0.055) / 1.055) ** 2.4 for i in range(256)]
    pix_n = w * h
    area_thresh = 0.25 * pix_n

    prev_l: list[float] | None = None
    prev_r: list[float] | None = None
    prev_g: list[float] | None = None
    prev_b: list[float] | None = None
    # Track opposing transition pairs (WCAG 2.2 flash = a pair of opposing transitions: e.g. up then down)
    gen_state = 0  # +1 last large jump up, -1 last large jump down
    gen_pair_open = False
    red_state = 0
    red_pair_open = False
    flash_times: list[float] = []
    red_flash_events = 0
    n_frames = 0
    stderr_txt = ""
    rc = 0
    deadline = time.monotonic() + 180.0

    try:
        # Redirect stderr to a temp file (not PIPE) so >64 KB stderr never deadlocks stdout reads.
        with tempfile.TemporaryFile() as err_fh:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err_fh)
            assert proc.stdout is not None
            try:
                while n_frames < max_frames:
                    if time.monotonic() > deadline:
                        proc.kill()
                        proc.wait(timeout=5)
                        return {"checked": False, "error": "WCAG flash triage timed out after 180s", "frames_sampled": n_frames, "max_flashes_per_sec": 0, "red_flash_events": 0}
                    chunk = proc.stdout.read(frame_bytes)
                    if len(chunk) < frame_bytes:
                        break
                    fi = n_frames
                    n_frames += 1
                    cur_l = [0.0] * pix_n
                    cur_r = [0.0] * pix_n
                    cur_g = [0.0] * pix_n
                    cur_b = [0.0] * pix_n
                    for p in range(pix_n):
                        r = lut[chunk[3 * p]]
                        g = lut[chunk[3 * p + 1]]
                        b = lut[chunk[3 * p + 2]]
                        cur_r[p], cur_g[p], cur_b[p] = r, g, b
                        cur_l[p] = 0.2126 * r + 0.7152 * g + 0.0722 * b

                    if prev_l is not None and prev_r is not None and prev_g is not None and prev_b is not None:
                        up_cnt = 0
                        down_cnt = 0
                        red_up_cnt = 0
                        red_down_cnt = 0
                        for p in range(pix_n):
                            dl = cur_l[p] - prev_l[p]
                            darker = min(cur_l[p], prev_l[p])
                            if abs(dl) >= 0.10 and darker < 0.80:
                                if dl > 0:
                                    up_cnt += 1
                                else:
                                    down_cnt += 1
                            # Normative WCAG 2.2 saturated red flash formula
                            s1 = prev_r[p] + prev_g[p] + prev_b[p]
                            s2 = cur_r[p] + cur_g[p] + cur_b[p]
                            sat1 = (prev_r[p] / s1 >= 0.8) if s1 > 0 else False
                            sat2 = (cur_r[p] / s2 >= 0.8) if s2 > 0 else False
                            if sat1 or sat2:
                                v1 = max(0.0, (prev_r[p] - prev_g[p] - prev_b[p]) * 320.0)
                                v2 = max(0.0, (cur_r[p] - cur_g[p] - cur_b[p]) * 320.0)
                                dv = v2 - v1
                                if dv > 20.0:
                                    red_up_cnt += 1
                                elif dv < -20.0:
                                    red_down_cnt += 1

                        frame_flashed = False
                        cur_dir = 1 if up_cnt > area_thresh else (-1 if down_cnt > area_thresh else 0)
                        if cur_dir != 0:
                            if gen_state != 0 and cur_dir != gen_state:
                                if gen_pair_open:
                                    frame_flashed = True
                                    gen_pair_open = False
                                else:
                                    gen_pair_open = True
                            elif gen_state == 0:
                                gen_pair_open = True
                            gen_state = cur_dir

                        cur_rdir = 1 if red_up_cnt > area_thresh else (-1 if red_down_cnt > area_thresh else 0)
                        if cur_rdir != 0:
                            if red_state != 0 and cur_rdir != red_state:
                                if red_pair_open:
                                    red_flash_events += 1
                                    frame_flashed = True
                                    red_pair_open = False
                                else:
                                    red_pair_open = True
                            elif red_state == 0:
                                red_pair_open = True
                            red_state = cur_rdir

                        if frame_flashed:
                            flash_times.append(fi / fps_sample)

                    prev_l, prev_r, prev_g, prev_b = cur_l, cur_r, cur_g, cur_b
            finally:
                proc.stdout.close()
                rc = proc.wait(timeout=30)
            err_fh.seek(0)
            stderr_txt = err_fh.read(65536).decode("utf-8", errors="replace").strip()
    except Exception as exc:
        return {"checked": False, "error": str(exc)[:200], "frames_sampled": n_frames, "max_flashes_per_sec": 0, "red_flash_events": 0}

    if rc != 0 or n_frames < 3:
        return {
            "checked": rc == 0,
            "error": (stderr_txt[:200] or f"ffmpeg exited {rc}") if rc != 0 else None,
            "frames_sampled": n_frames,
            "max_flashes_per_sec": 0,
            "red_flash_events": 0,
        }

    # Max flash pairs in any 1.0 s sliding window
    max_win = 0
    for i, t in enumerate(flash_times):
        cnt = sum(1 for t2 in flash_times[i:] if t2 - t < 1.0)
        max_win = max(max_win, cnt)
    return {
        "checked": True,
        "fps_sampled": round(fps_sample, 3),
        "frames_sampled": n_frames,
        "max_flashes_per_sec": max_win,
        "red_flash_events": red_flash_events,
        "note": "Triage only (native FPS clamped 12-60 fps, capped at first 300s); certified broadcast PSE requires Harding FPA / BT.1702 meter",
    }


def run_verify(
    path: str,
    profile: str = "youtube-long",
    reference: str | None = None,
    check_flash: bool = False,
    allow_hdr: bool = False,
    allow_alpha: bool = False,
    allow_no_audio: bool = False,
    allow_srgb_review: bool = False,
    target_lufs: float | None = None,
    max_tp: float | None = None,
) -> dict[str, Any]:
    """Full deterministic post-render verification with Clean-Trap exemptions and 3-state gate."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"status": "COULD_NOT_LOOK", "reason": "ffmpeg not found in PATH", "findings": [], "counts": {"blocker": 0, "high": 0, "medium": 0, "low": 0}}

    if profile not in PROFILE_RULES:
        return {
            "status": "BLOCKED",
            "findings": [{"code": "INVALID_PROFILE", "severity": "blocker", "detail": f"Unknown profile {profile!r}; valid: {sorted(PROFILE_RULES)}"}],
            "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0, "info": 0},
        }
    rules = PROFILE_RULES[profile]
    eff_lufs = float(target_lufs) if target_lufs is not None else float(rules["lufs"])
    eff_max_tp = float(max_tp) if max_tp is not None else float(rules["max_tp"])
    probe = run_probe([path], check_audio=True, check_packets=True)
    if probe.get("status") != "OK" or not probe["files"]:
        return {"status": "BLOCKED", "probe": probe, "findings": probe.get("findings", []), "counts": probe.get("counts", {})}

    finfo = probe["files"][0]
    fatal_probe_codes = {"BLOCKED_JXL_MAGIC", "FILE_NOT_FOUND", "FFPROBE_FAILED"}
    if not finfo.get("exists") or any(pf.get("code") in fatal_probe_codes for pf in finfo.get("findings", [])):
        return {
            "status": "BLOCKED",
            "profile": profile,
            "file": path,
            "probe": probe,
            "findings": finfo.get("findings", []),
            "counts": probe.get("counts", {}),
        }

    findings: list[dict[str, Any]] = []
    # Carry forward probe findings; promote delivery ship-breakers (VFR, clipping, unbaked rotation/flip, packet failure) to blocker.
    promote_to_blocker = {
        "SOURCE_VFR_DETECTED",
        "PACKET_PROBE_FAILED",
        "AUDIO_HARD_CLIPPING",
        "AUDIO_ALL_SILENT",
        "DISPLAY_MATRIX_ROTATION",
        "DISPLAY_MATRIX_FLIP",
        "AUDIO_PROBE_FAILED",
    }
    carry_codes = {
        "BLOCKED_JXL_MAGIC", "FFPROBE_FAILED", "DTS_NON_MONOTONIC", "ODD_DIMENSIONS",
        "AUDIO_NAN_INF", "AUDIO_DEAD_CHANNEL", "AUDIO_PHASE_INVERTED", "AUDIO_DC_OFFSET",
        "AUDIO_HARD_CLIPPING", "AUDIO_ALL_SILENT", "AUDIO_LR_IMBALANCE", "AUDIO_PROBE_FAILED",
        "SOURCE_VFR_DETECTED", "PACKET_PROBE_FAILED", "NON_SQUARE_SAR",
        "DISPLAY_MATRIX_ROTATION", "DISPLAY_MATRIX_FLIP", "UPSTREAM_C2PA_PRESENT",
    }
    for pf in finfo.get("findings", []):
        code = pf["code"]
        if code == "AUDIO_ALL_SILENT" and allow_no_audio:
            continue
        if code in carry_codes or code.startswith(("PROMPT_INJECTION_", "UNICODE_", "BIDI_", "BASE64_", "SECRET_LEAK_", "ZERO_WIDTH_", "VARIATION_SELECTOR_")):
            item = dict(pf)
            if code in promote_to_blocker:
                item["severity"] = "blocker"
            findings.append(item)

    dur_s = float(finfo.get("duration_s") or 0.0)
    size_mb = (finfo.get("size_bytes") or 0) / (1024 * 1024)
    v = finfo.get("video") or {}
    a = finfo.get("audio") or {}
    a_streams = finfo.get("audio_streams") or ([a] if a else [])
    bmff = finfo.get("container") or {}
    ff_in = local_ffmpeg_input_path(path)

    # 1. Strict bitstream null-decode check (map all audio streams + primary video)
    dec_maps = (["-map", "0:V:0"] if v else []) + [tok for idx in range(len(a_streams)) for tok in ("-map", f"0:a:{idx}")]
    if dec_maps:
        dec = _run([
            ffmpeg, "-nostdin", "-hide_banner", "-v", "error", "-xerror",
            "-err_detect", "+crccheck+bitstream+buffer",
            *safe_ffmpeg_input_flags(False),
            "-i", ff_in, *dec_maps, "-map_metadata", "-1", "-f", "null", "-",
        ], timeout=180)
        decode_ok = (dec.returncode == 0) and not (dec.stderr or "").strip()
        if not decode_ok:
            findings.append({
                "code": "BITSTREAM_DECODE_ERROR",
                "severity": "blocker",
                "detail": (dec.stderr or f"ffmpeg decode exited {dec.returncode}").strip()[:240],
            })
    else:
        decode_ok = False
        findings.append({"code": "NO_MEDIA_STREAMS", "severity": "blocker", "detail": "File contains neither video nor audio streams"})

    # 2. Delivery container, codec, chroma, color & platform limits
    if bmff.get("is_isobmff") and bmff.get("faststart") is False:
        findings.append({"code": "MP4_MISSING_FASTSTART", "severity": "high", "detail": "MP4 moov atom appears after mdat; re-mux with -movflags +faststart"})
    if bmff.get("has_gama"):
        findings.append({"code": "QUICKTIME_LEGACY_GAMA_ATOM", "severity": "high", "detail": "MOV/MP4 contains legacy QuickTime 'gama' atom that shifts gamma across macOS/web players; strip and write nclx 1-1-1"})
    if v:
        pix = v.get("pix_fmt")
        col = v.get("color") or {}
        is_hdr = bool(col.get("is_hdr"))
        hdr_exempt = allow_hdr and is_hdr
        alpha_exempt = allow_alpha and pix in _ALPHA_PIX_FMTS
        if not allow_hdr and is_hdr:
            findings.append({"code": "UNINTENDED_HDR_DELIVERY", "severity": "blocker", "detail": f"HDR stream ({col.get('transfer')}) delivered to SDR profile '{profile}' without --allow-hdr"})
        if hdr_exempt:
            if pix not in _HDR_PIX_FMTS:
                findings.append({"code": "HDR_INVALID_PIX_FMT", "severity": "blocker", "detail": f"HDR delivery requires 10/12-bit pix_fmt ({sorted(_HDR_PIX_FMTS)}), got {pix}"})
        elif alpha_exempt:
            pass
        elif pix != "yuv420p":
            findings.append({"code": "DELIVERY_NON_YUV420P", "severity": "blocker", "detail": f"Rendered pix_fmt={pix} breaks QuickTime/Safari/mobile decoders (require yuv420p)"})
        if v.get("codec") == "hevc" and v.get("codec_tag") != "hvc1":
            findings.append({"code": "HEVC_BAD_CODEC_TAG", "severity": "high", "detail": f"HEVC tag is {v.get('codec_tag')!r}, require 'hvc1' for Apple compatibility"})
        if not hdr_exempt and not alpha_exempt:
            ok_trc = col.get("transfer") in ("bt709", "iec61966-2-1" if allow_srgb_review else "bt709")
            if col.get("primaries") != "bt709" or not ok_trc or col.get("space") != "bt709":
                findings.append({
                    "code": "COLOR_TAGS_NOT_BT709_111",
                    "severity": "medium",
                    "detail": f"Color tags ({col.get('primaries')}/{col.get('transfer')}/{col.get('space')}) do not match Rec.709 1-1-1",
                })
            if col.get("range") == "pc" and not allow_srgb_review:
                findings.append({
                    "code": "FULL_RANGE_COLOR_DELIVERY",
                    "severity": "high",
                    "detail": "Delivered video uses full-range (pc) luma instead of limited/tv range; convert with zscale=rin=full:r=limited",
                })
        disp_w, disp_h = _display_dims(v)
        if rules["vertical"] and disp_w > disp_h:
            findings.append({"code": "PROFILE_WRONG_ORIENTATION", "severity": "blocker", "detail": f"Profile '{profile}' expects vertical 9:16, got {disp_w}x{disp_h} (rot={v.get('rotation_deg', 0)}°)"})
        elif rules.get("landscape") and disp_h > disp_w:
            findings.append({"code": "PROFILE_WRONG_ORIENTATION", "severity": "blocker", "detail": f"Profile '{profile}' expects landscape 16:9, got vertical {disp_w}x{disp_h} (rot={v.get('rotation_deg', 0)}°)"})
    if dur_s > rules["max_dur"]:
        findings.append({"code": "PROFILE_DURATION_EXCEEDED", "severity": "blocker", "detail": f"Duration {dur_s:.1f}s exceeds '{profile}' max {rules['max_dur']}s"})
    if size_mb > rules["max_mb"]:
        findings.append({"code": "PROFILE_SIZE_EXCEEDED", "severity": "blocker", "detail": f"File size {size_mb:.1f} MB exceeds '{profile}' max {rules['max_mb']} MB"})
    elif rules.get("ig_reels_mb") and size_mb > rules["ig_reels_mb"]:
        findings.append({"code": "IG_REELS_API_SIZE_LIMIT", "severity": "medium", "detail": f"File size {size_mb:.1f} MB exceeds Instagram Reels Graph API 300 MB limit (valid for YouTube Shorts/TikTok)"})

    # 3. Single-pass visual defect scan (only when video stream exists): blackdetect + freezedetect + idet
    black_spans: list[dict[str, float]] = []
    freeze_spans: list[dict[str, float]] = []
    interlaced_ratio = 0.0
    if v:
        qc_cmd = [
            ffmpeg, "-nostdin", "-hide_banner", "-nostats",
            *safe_ffmpeg_input_flags(False),
            "-i", ff_in, "-map", "0:V:0", "-an", "-map_metadata", "-1",
            "-vf", "blackdetect=d=0.08:pix_th=0.12:pic_th=0.96,freezedetect=n=-50dB:d=0.5,idet",
            "-f", "null", "-",
        ]
        qc_res = _run(qc_cmd, timeout=180)
        qc_log = ffmpeg_post_output_log((qc_res.stderr or "") + "\n" + (qc_res.stdout or ""))
        if qc_res.returncode != 0:
            findings.append({"code": "VISUAL_QC_PASS_FAILED", "severity": "blocker", "detail": (qc_res.stderr or f"ffmpeg qc exited {qc_res.returncode}").strip()[:200]})

        # Parse filter-anchored black spans (exempt Clean Traps: white-on-black title cards YMAX>=180 and non-autoplay head/tail fades <= 2.5s)
        for m in re.finditer(
            r"^\[(?:Parsed_)?blackdetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)",
            qc_log,
            re.M,
        ):
            bs, be, bd = float(m.group(1)), float(m.group(2)), float(m.group(3))
            black_spans.append({"start": bs, "end": be, "duration": bd})
            is_head = bs <= 0.08
            is_tail = dur_s > 0 and (dur_s - be) <= 0.12
            if (is_head or is_tail) and not rules["autoplay_feed"] and bd <= 2.5 and not (dur_s > 0 and bd >= max(0.5, dur_s - 0.15)):
                continue  # Clean Trap: intentional head/tail fade-from-black
            # Check midpoint 8-bit YMAX to exempt clean white-on-black title/hook cards (YMAX >= 180) on all branches
            sig = _probe_frame_luma(ffmpeg, ff_in, (bs + be) / 2.0)
            if sig.get("YMAX", 0.0) >= 180.0:
                continue
            if dur_s > 0 and bd >= max(0.5, dur_s - 0.15):
                findings.append({"code": "ALL_BLACK_VIDEO", "severity": "blocker", "detail": f"Entire video is black ({bs:.2f}s..{be:.2f}s, {bd:.2f}s of {dur_s:.2f}s)"})
            elif is_head and rules["autoplay_feed"] and bd >= 0.08:
                findings.append({"code": "AUTOPLAY_HEAD_BLACK", "severity": "high", "detail": f"Autoplay feed '{profile}' opens with {bd:.2f}s black screen"})
            elif is_tail and rules["autoplay_feed"] and bd >= 0.5:
                findings.append({"code": "AUTOPLAY_TAIL_BLACK", "severity": "high", "detail": f"Autoplay feed '{profile}' ends with {bd:.2f}s trailing black screen"})
            elif is_head or is_tail:
                if bd > 2.5:
                    findings.append({"code": "EXCESSIVE_EDGE_BLACK", "severity": "high", "detail": f"Excessive opening/trailing black span {bs:.2f}s..{be:.2f}s ({bd:.2f}s > 2.5s fade ceiling)"})
            else:
                sev = "blocker" if bd >= 0.5 else "high"
                findings.append({"code": "MID_PROGRAM_BLACK_FLASH", "severity": sev, "detail": f"Mid-program black span {bs:.2f}s..{be:.2f}s ({bd:.2f}s)"})

        # Parse filter-anchored freeze spans (line-by-line state machine)
        f_start: float | None = None
        for line in qc_log.splitlines():
            if not re.match(r"^\[(?:Parsed_)?freezedetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", line):
                continue
            ms = re.search(r"freeze_start:\s*([\d.]+)", line)
            if ms:
                f_start = float(ms.group(1))
            me = re.search(r"freeze_end:\s*([\d.]+)", line)
            if me and f_start is not None:
                fe = float(me.group(1))
                freeze_spans.append({"start": f_start, "end": fe, "duration": round(fe - f_start, 3)})
                f_start = None
        if f_start is not None and dur_s > f_start:
            freeze_spans.append({"start": f_start, "end": dur_s, "duration": round(dur_s - f_start, 3)})

        for fs in freeze_spans:
            if fs["duration"] < 1.5:
                continue
            mid_sig = _probe_frame_luma(ffmpeg, ff_in, (fs["start"] + fs["end"]) / 2.0)
            y_min = mid_sig.get("YMIN", 0.0)
            y_avg = mid_sig.get("YAVG", 0.0)
            y_max = mid_sig.get("YMAX", 0.0)
            # TV-range pure white is Y=235 (full-range Y=255); require flat uniform white so real white-bg UI with dark text passes!
            if y_min >= 230.0 and y_avg >= 232.0 and (y_max - y_min) <= 4.0:
                findings.append({
                    "code": "BLANK_WHITE_FRAME_RENDER",
                    "severity": "blocker",
                    "detail": f"Solid blank-white frozen frame span {fs['start']:.2f}s..{fs['end']:.2f}s ({fs['duration']:.2f}s; likely unloaded browser/canvas render)",
                })
                continue
            # Clean Trap: static screencast/tutorial slides with active PER-SPAN narration up to 30s
            if rules["static_ok"] and a and fs["duration"] <= 30.0:
                span_mean = _probe_span_audio_mean_db(ffmpeg, ff_in, fs["start"], fs["duration"])
                if span_mean is not None and math.isfinite(span_mean) and span_mean > -45.0:
                    continue
            findings.append({"code": "VIDEO_FROZEN_FRAME", "severity": "blocker" if fs["duration"] >= 2.0 else "high", "detail": f"Frozen video span {fs['start']:.2f}s..{fs['end']:.2f}s ({fs['duration']:.2f}s)"})

        # Parse LAST filter-anchored idet Multi frame detection line (interlaced broadcast video requires >= 240 lines; sub-240p patterns false-trigger idet)
        idet_matches = re.findall(
            r"^\[(?:Parsed_)?idet(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*Multi frame detection:\s*TFF:\s*(\d+)\s+BFF:\s*(\d+)\s+Progressive:\s*(\d+)\s+Undetermined:\s*(\d+)",
            qc_log,
            re.M,
        )
        if idet_matches:
            tff, bff, prog = int(idet_matches[-1][0]), int(idet_matches[-1][1]), int(idet_matches[-1][2])
            denom = max(1, tff + bff + prog)
            interlaced_ratio = (tff + bff) / denom
            _, disp_h_qc = _display_dims(v)
            if disp_h_qc >= 240 and interlaced_ratio >= 0.10 and (max(tff, bff) / max(1, min(tff, bff)) >= 6.0):
                findings.append({"code": "VIDEO_INTERLACED_COMBING", "severity": "blocker", "detail": f"Interlaced combing detected (ratio={interlaced_ratio:.2%}, TFF={tff}, BFF={bff}, Prog={prog})"})

    # 4. Audio loudness, sample rate, true peak & asymmetric ITU-R BT.1359 A/V sync gates
    av_delta_ms: float | None = None
    if not a:
        if not allow_no_audio:
            findings.append({"code": "AUDIO_STREAM_MISSING", "severity": "blocker", "detail": "No audio stream present (pass --allow-no-audio for intentionally silent deliverables)"})
    else:
        lra_lo, lra_hi = rules["lra"]
        for a_idx, aus in enumerate(a_streams):
            sr = int(aus.get("sample_rate") or 0)
            t_label = f" (track 0:a:{a_idx})" if len(a_streams) > 1 else ""
            if sr not in (44100, 48000):
                findings.append({
                    "code": "AUDIO_BAD_SAMPLE_RATE",
                    "severity": "blocker",
                    "detail": f"Audio sample rate {sr} Hz{t_label} is non-standard for delivery (require 48000 Hz; 44100 Hz acceptable for legacy audio-only)",
                })
            hyg = aus.get("hygiene") or {}
            lufs = hyg.get("integrated_lufs")
            tp = hyg.get("true_peak_dbtp")
            lra = hyg.get("lra_lu")
            if lufs is None or not math.isfinite(lufs) or lufs < -60.0:
                if not allow_no_audio:
                    findings.append({"code": "AUDIO_SILENT_OR_DROPPED", "severity": "blocker", "detail": f"Audio{t_label} integrated loudness is {lufs} LUFS (effectively silent)"})
            else:
                lufs_dev = abs(lufs - eff_lufs)
                if lufs_dev > rules["tol"]:
                    sev_lufs = "medium" if lufs_dev <= 2.5 else ("high" if lufs_dev <= 3.5 else "blocker")
                    findings.append({
                        "code": "AUDIO_LOUDNESS_OUT_OF_RANGE",
                        "severity": sev_lufs,
                        "detail": f"Integrated loudness {lufs:.1f} LUFS{t_label} deviates from '{profile}' target {eff_lufs:.1f} ± {rules['tol']:.1f} LUFS",
                    })
            if tp is not None and math.isfinite(tp) and tp > eff_max_tp + 0.05:
                findings.append({
                    "code": "AUDIO_TRUE_PEAK_EXCEEDED",
                    "severity": "blocker" if tp > (eff_max_tp + 0.5) else "high",
                    "detail": f"True peak {tp:+.2f} dBTP{t_label} exceeds {eff_max_tp:.1f} dBTP ceiling",
                })
            if dur_s >= 60.0 and lra is not None and (lra < lra_lo or lra > lra_hi):
                findings.append({"code": "AUDIO_LRA_OUT_OF_BOUNDS", "severity": "medium", "detail": f"Loudness Range {lra:.1f} LU{t_label} outside {lra_lo:.1f}–{lra_hi:.1f} LU for '{profile}' (dur={dur_s:.1f}s)"})

        # A/V duration delta & asymmetric ITU-R BT.1359 sync bounds (exempt AAC priming [-50ms, 0ms])
        if v and v.get("duration_s") is not None and a.get("duration_s") is not None:
            av_delta_ms = round(abs(float(v["duration_s"]) - float(a["duration_s"])) * 1000.0, 1)
            if av_delta_ms > 250.0:
                findings.append({"code": "AV_DURATION_DRIFT", "severity": "blocker", "detail": f"Video ({v['duration_s']}s) vs audio ({a['duration_s']}s) duration delta {av_delta_ms:.1f} ms (> 250 ms)"})
            elif av_delta_ms > 100.0:
                findings.append({"code": "AV_DURATION_DRIFT_WARN", "severity": "medium", "detail": f"Video vs audio duration delta {av_delta_ms:.1f} ms (> 100 ms)"})
            a_st_ms = float(a.get("start_time_s") or 0.0) * 1000.0
            v_st_ms = float(v.get("start_time_s") or 0.0) * 1000.0
            # Positive => audio starts after video (audio lags); Negative => audio starts before video (audio leads)
            offset_ms = a_st_ms - v_st_ms
            if not (-50.0 <= offset_ms <= 0.0):
                if offset_ms < -50.0:
                    sev = "blocker" if offset_ms < -90.0 else "high"
                    findings.append({"code": "AV_START_TIME_OFFSET", "severity": sev, "detail": f"Audio leads video by {abs(offset_ms):.1f} ms (offset={offset_ms:+.1f} ms; ITU-R BT.1359 lead limit -90 ms)"})
                elif offset_ms > 45.0:
                    sev = "blocker" if offset_ms > 125.0 else "high"
                    findings.append({"code": "AV_START_TIME_OFFSET", "severity": sev, "detail": f"Audio lags video by {offset_ms:.1f} ms (offset={offset_ms:+.1f} ms; ITU-R BT.1359 lag limit +125 ms)"})

    # 5. Optional full-reference PSNR/SSIM comparison (filter-anchored to defeat metadata injection!)
    fr_metrics: dict[str, Any] | None = None
    if reference:
        if not os.path.isfile(reference):
            findings.append({"code": "REFERENCE_NOT_FOUND", "severity": "blocker", "detail": f"Reference file not found: {reference}"})
        elif check_jxl_magic(reference):
            findings.append({"code": "BLOCKED_JXL_MAGIC", "severity": "blocker", "file": reference, "detail": "Reference starts with JPEG XL magic bytes; blocked before ffmpeg"})
        elif v:
            findings.extend(lint_untrusted_text(os.path.basename(reference), source=f"filename:{reference}"))
            fr_res = _run([
                ffmpeg, "-nostdin", "-hide_banner", "-nostats",
                *safe_ffmpeg_input_flags(False), "-i", ff_in,
                *safe_ffmpeg_input_flags(False), "-i", local_ffmpeg_input_path(reference),
                "-map_metadata", "-1",
                "-filter_complex", "[0:V:0]setpts=PTS-STARTPTS,split=2[d1][d2];[1:V:0]setpts=PTS-STARTPTS,split=2[r1][r2];[d1][r1]ssim;[d2][r2]psnr",
                "-f", "null", "-",
            ], timeout=180)
            fr_log = ffmpeg_post_output_log((fr_res.stderr or "") + "\n" + (fr_res.stdout or ""))
            if fr_res.returncode != 0:
                findings.append({"code": "FULL_REF_COMPARE_FAILED", "severity": "blocker", "detail": (fr_res.stderr or f"ssim/psnr exited {fr_res.returncode}").strip()[:200]})
            sm_all = re.findall(r"^\[(?:Parsed_)?ssim(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*SSIM\b.*?\bAll:([\d.]+)", fr_log, re.M)
            pm_all = re.findall(r"^\[(?:Parsed_)?psnr(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*PSNR\b.*?\baverage:([\d.]+|inf)", fr_log, re.M)
            fr_metrics = {"ssim": float(sm_all[-1]) if sm_all else None, "psnr_db": float(pm_all[-1]) if pm_all else None}
            if fr_res.returncode == 0 and (fr_metrics["ssim"] is None or fr_metrics["psnr_db"] is None):
                findings.append({"code": "FULL_REF_COMPARE_FAILED", "severity": "blocker", "detail": "SSIM/PSNR filter did not emit anchored summary metrics"})
            if fr_metrics["ssim"] is not None and fr_metrics["ssim"] < 0.85:
                findings.append({"code": "FULL_REF_LOW_SSIM", "severity": "blocker", "detail": f"SSIM {fr_metrics['ssim']:.4f} < 0.85 against reference"})
            if fr_metrics["psnr_db"] is not None and math.isfinite(fr_metrics["psnr_db"]) and fr_metrics["psnr_db"] < 30.0:
                findings.append({"code": "FULL_REF_LOW_PSNR", "severity": "blocker", "detail": f"PSNR {fr_metrics['psnr_db']:.2f} dB < 30.0 dB against reference"})

    # 6. Optional WCAG 2.2 SC 2.3.1 flash triage at native FPS (video streams only)
    src_fps = v.get("r_fps") or v.get("avg_fps") if v else None
    flash_info = _check_wcag_flashes(ffmpeg, path, source_fps=src_fps) if (check_flash and v) else None
    if flash_info and not flash_info.get("checked"):
        findings.append({"code": "VISUAL_QC_PASS_FAILED", "severity": "blocker", "detail": f"WCAG flash triage failed: {flash_info.get('error') or 'insufficient frames/non-zero exit'}"})
    elif flash_info and flash_info.get("checked") and flash_info["max_flashes_per_sec"] > 3:
        findings.append({
            "code": "WCAG_PHOTOSENSITIVITY_FLASH_TRIAGE",
            "severity": "blocker",
            "detail": f"Detected {flash_info['max_flashes_per_sec']} opposing flash pairs/s (>3/s WCAG 2.3.1 triage limit; red_events={flash_info['red_flash_events']})",
        })

    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("blocker", "high", "medium", "low", "info")}
    gate = "BLOCKED" if counts["blocker"] > 0 else ("NEEDS_WORK" if counts["high"] > 0 else "READY")
    return {
        "schema": "video_receipt/1.1.0",
        "status": gate,
        "profile": profile,
        "file": path,
        "sha256": finfo.get("sha256"),
        "metrics": {
            "duration_s": dur_s,
            "size_mb": round(size_mb, 3),
            "decode_ok": decode_ok,
            "av_delta_ms": av_delta_ms,
            "black_spans": black_spans,
            "freeze_spans": freeze_spans,
            "interlaced_ratio": round(interlaced_ratio, 4),
            "has_c2pa_box": bool(bmff.get("has_c2pa_box")),
            "video": v,
            "audio": a,
            "full_ref": fr_metrics,
            "flash_triage": flash_info,
        },
        "findings": findings,
        "counts": counts,
    }


def _fmt_tc(sec: float) -> str:
    m, s = divmod(max(0.0, sec), 60.0)
    return f"{int(m):02d}:{s:05.2f}"


def run_contact_sheet(
    path: str,
    out_path: str,
    profile: str = "youtube-long",
    timestamps: list[float] | None = None,
    from_verify: str | None = None,
    cols: int | None = None,
    rows: int | None = None,
) -> dict[str, Any]:
    """Generate a timecoded visual QA contact sheet with safe-zone guides and exact source timestamps."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return {"status": "COULD_NOT_LOOK", "reason": "ffmpeg not found in PATH"}
    if profile not in PROFILE_RULES:
        return {"status": "BLOCKED", "reason": f"Unknown profile {profile!r}"}
    if not out_path or out_path.strip() == "-" or "://" in out_path or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", out_path):
        return {"status": "BLOCKED", "reason": f"out_path must be a local filesystem path, got {out_path!r}"}

    seeded_ts: list[float] = list(timestamps or [])
    if from_verify:
        if not os.path.isfile(from_verify):
            return {"status": "BLOCKED", "reason": f"--from-verify file not found: {from_verify}"}
        try:
            with open(from_verify, "r", encoding="utf-8") as fh:
                vrec = json.load(fh)
            mets = vrec.get("metrics") or {}
            for sp in (mets.get("black_spans") or []) + (mets.get("freeze_spans") or []):
                if isinstance(sp, dict) and isinstance(sp.get("start"), (int, float)) and isinstance(sp.get("end"), (int, float)):
                    seeded_ts.append((float(sp["start"]) + float(sp["end"])) / 2.0)
        except Exception as exc:
            return {"status": "BLOCKED", "reason": f"Failed to parse --from-verify JSON: {exc}"}

    probe = run_probe([path], check_audio=False, check_packets=False)
    if probe.get("status") != "OK" or not probe["files"]:
        return {"status": "BLOCKED", "reason": "probe failed"}

    finfo = probe["files"][0]
    fatal_probe_codes = {"BLOCKED_JXL_MAGIC", "FILE_NOT_FOUND", "FFPROBE_FAILED"}
    if not finfo.get("exists") or any(pf.get("code") in fatal_probe_codes for pf in finfo.get("findings", [])):
        return {"status": "BLOCKED", "reason": f"probe blocked: {[f.get('code') for f in finfo.get('findings', [])]}"}
    v = finfo.get("video") or {}
    if not v:
        return {"status": "BLOCKED", "reason": "No video stream present for contact sheet"}

    dur = float(finfo.get("duration_s") or 0.0)
    disp_w, disp_h = _display_dims(v)
    if disp_w <= 0 or disp_h <= 0:
        disp_w, disp_h = 1920, 1080
    is_vert = disp_h > disp_w
    cols = cols if cols is not None else (5 if is_vert else 4)
    rows = rows if rows is not None else (3 if is_vert else 4)
    if not (1 <= cols <= 12 and 1 <= rows <= 12):
        return {"status": "BLOCKED", "reason": f"cols/rows must be in 1..12, got {cols}x{rows}"}
    tile_w, tile_h = (270, 480) if is_vert else (384, 216)
    total_tiles = cols * rows

    # Priority sample timestamps: first/last anchors + supplied/verify anomalies + uniform stratified fill
    picks: list[float] = []
    if dur > 0:
        picks.append(min(0.05, dur * 0.01))
        picks.append(max(0.0, dur - 0.1))
    for t in seeded_ts:
        if math.isfinite(t) and 0.0 <= t <= dur and all(abs(t - p) >= 0.15 for p in picks):
            picks.append(t)
    step = dur / max(1, total_tiles + 1)
    idx = 1
    while len(picks) < total_tiles and idx <= total_tiles * 3:
        cand = round(step * idx, 3)
        idx += 1
        if cand <= dur and all(abs(cand - p) >= 0.12 for p in picks):
            picks.append(cand)
    picks = sorted(picks[:total_tiles])

    # Normalize non-square SAR before safe-zone overlay so anamorphic video renders undistorted.
    sar_norm = "scale='trunc(iw*sar/2)*2:trunc(ih/2)*2',setsar=1"
    if is_vert and profile == "paid-ad-ugc":
        # social_ads_strict (120..780, 288..1248 on 1080x1920)
        box = "drawbox=x=iw*0.1111:y=ih*0.15:w=iw*0.6111:h=ih*0.50:color=yellow@0.75:t=4"
    elif is_vert:
        # social_organic (90..900, 250..1410 on 1080x1920)
        box = "drawbox=x=iw*0.0833:y=ih*0.1302:w=iw*0.7500:h=ih*0.6042:color=yellow@0.75:t=4"
    else:
        # 16:9 90% Title Safe
        box = "drawbox=x=iw*0.05:y=ih*0.05:w=iw*0.90:h=ih*0.90:color=yellow@0.75:t=3"

    abs_out = os.path.abspath(out_path)
    os.makedirs(os.path.dirname(abs_out), exist_ok=True)
    ff_in = local_ffmpeg_input_path(path)
    tile_manifest: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="vrec_sheet_") as td:
        tile_paths: list[str] = []
        for ts in picks:
            seq_idx = len(tile_paths)
            tfile = os.path.join(td, f"tile_{seq_idx:02d}.png")
            label = _fmt_tc(ts).replace(":", r"\:")
            vf_parts = [sar_norm, box, f"scale={tile_w}:{tile_h}:force_original_aspect_ratio=decrease,pad={tile_w}:{tile_h}:(ow-iw)/2:(oh-ih)/2:color=black"]
            # Draw orchestrator-computed exact source timestamp (avoids Report 59 %{eif:n} bug!)
            vf_parts.append(f"drawtext=text='{label}':x=6:y=6:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.7:expansion=none")
            res = _run([
                ffmpeg, "-nostdin", "-hide_banner", "-v", "error",
                *safe_ffmpeg_input_flags(False),
                "-ss", f"{ts:.3f}", "-i", ff_in, "-map", "0:V:0",
                "-frames:v", "1", "-vf", ",".join(vf_parts), local_ffmpeg_input_path(tfile),
            ], timeout=30)
            # Fallback without drawtext if fontconfig/freetype unavailable in minimal container
            if res.returncode != 0 or not os.path.exists(tfile):
                _run([
                    ffmpeg, "-nostdin", "-hide_banner", "-v", "error",
                    *safe_ffmpeg_input_flags(False),
                    "-ss", f"{ts:.3f}", "-i", ff_in, "-map", "0:V:0",
                    "-frames:v", "1", "-vf", ",".join(vf_parts[:-1]), local_ffmpeg_input_path(tfile),
                ], timeout=30)
            if os.path.exists(tfile):
                tile_paths.append(tfile)
                tile_manifest.append({"tile": seq_idx, "timestamp_s": round(ts, 3), "timecode": _fmt_tc(ts)})

        if not tile_paths:
            return {"status": "BLOCKED", "reason": "Failed to extract any contact-sheet frames"}

        # Stitch contiguous tiles via image2 pattern + tile filter (with hardened local file whitelist)
        stitch = _run([
            ffmpeg, "-nostdin", "-hide_banner", "-y", "-v", "error",
            *safe_ffmpeg_input_flags(False),
            "-framerate", "1", "-i", os.path.join(td, "tile_%02d.png"),
            "-vf", f"tile={cols}x{rows}:padding=4:margin=4:color=0x111111",
            "-frames:v", "1", "-update", "1", local_ffmpeg_input_path(abs_out),
        ], timeout=60)
        if stitch.returncode != 0 or not os.path.exists(abs_out):
            return {"status": "BLOCKED", "reason": (stitch.stderr or "tile stitch failed")[:200]}

    return {
        "status": "OK",
        "out_path": out_path,
        "profile": profile,
        "layout": f"{cols}x{rows}",
        "tile_size": f"{tile_w}x{tile_h}",
        "tiles": tile_manifest,
    }
