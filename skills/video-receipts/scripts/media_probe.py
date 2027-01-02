"""Host capability probing and hardened pre-flight media inspection for video-receipts."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
from fractions import Fraction
from typing import Any

from security_text import (
    check_jxl_magic,
    ffmpeg_post_output_log,
    lint_untrusted_text,
    local_ffmpeg_input_path,
    parse_iso_bmff,
    safe_ffmpeg_input_flags,
    scan_secrets_pii,
    sha256_file,
)


def _run(argv: list[str], timeout: int = 120) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(argv, 124, stdout="", stderr=f"Command timed out after {timeout}s: {exc}")


def parse_frac(val: str | None) -> float | None:
    if not val or val in ("0/0", "N/A", "nan"):
        return None
    try:
        if "/" in val:
            num, den = val.split("/", 1)
            d = float(den)
            return float(num) / d if d != 0 else None
        return float(val)
    except ValueError:
        return None


def run_capabilities() -> dict[str, Any]:
    """Inspect local ffmpeg/ffprobe build and optional video tooling without side effects."""
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    caps: dict[str, Any] = {
        "ffmpeg_path": ffmpeg,
        "ffprobe_path": ffprobe,
        "ffmpeg_version": None,
        "filters": {},
        "encoders": {},
        "build_flags": {},
        "optional_tools": {},
    }
    if ffmpeg:
        ver = _run([ffmpeg, "-version"], timeout=15)
        first = (ver.stdout or "").splitlines()[0] if ver.stdout else ""
        caps["ffmpeg_version"] = first
        conf = ver.stdout or ""
        for flag in ("libzimg", "libass", "libharfbuzz", "libfreetype", "libfontconfig", "libsoxr", "libvmaf", "libplacebo", "videotoolbox", "libx264", "libx265", "libvpx", "libjxl"):
            caps["build_flags"][flag] = f"--enable-{flag}" in conf

        flt = _run([ffmpeg, "-hide_banner", "-filters"], timeout=15).stdout or ""
        for name in ("zscale", "tonemap", "libplacebo", "ocio", "ass", "subtitles", "ebur128", "aphasemeter", "blackdetect", "freezedetect", "silencedetect", "idet", "scdet", "vfrdet", "libvmaf"):
            caps["filters"][name] = bool(re.search(rf"\b{re.escape(name)}\b", flt))

        enc = _run([ffmpeg, "-hide_banner", "-encoders"], timeout=15).stdout or ""
        for name in ("libx264", "libx265", "h264_videotoolbox", "hevc_videotoolbox", "h264_nvenc", "hevc_nvenc", "prores_ks", "prores_videotoolbox", "libvpx-vp9", "aac", "libopus"):
            caps["encoders"][name] = bool(re.search(rf"\b{re.escape(name)}\b", enc))

    for tool in ("c2patool", "xmllint", "whisper", "whisper-cli", "deepFilter", "auto-editor", "chromium", "google-chrome", "node", "npx"):
        caps["optional_tools"][tool] = shutil.which(tool) is not None
    return caps


def _probe_packets_vfr(ffprobe: str, path: str, r_fps: float | None, avg_fps: float | None, time_base: str | None) -> dict[str, Any]:
    """Packet-level sorted PTS delta VFR check with MKV 1 ms quantization clean-trap guard."""
    cmd = [
        ffprobe, "-v", "error",
        *safe_ffmpeg_input_flags(False),
        "-select_streams", "V:0",
        "-show_entries", "packet=pts_time,dts_time,duration_time,flags",
        "-of", "csv=p=0",
        "-i", local_ffmpeg_input_path(path),
    ]
    res = _run(cmd, timeout=90)
    if res.returncode != 0:
        return {
            "packet_count": 0,
            "vfr_status": "timeout" if res.returncode == 124 else "unknown",
            "error": (res.stderr or f"ffprobe exited {res.returncode}").strip()[:200],
            "min_delta_s": None,
            "max_delta_s": None,
            "delta_spread_s": None,
            "dup_pts_count": 0,
            "dts_non_monotonic": 0,
            "has_b_frames_packets": False,
            "max_gop_s": None,
        }
    pts_list: list[float] = []
    dts_non_monotonic = 0
    prev_dts: float | None = None
    b_frames_seen = False
    keyframe_pts: list[float] = []

    for line in (res.stdout or "").splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2:
            continue
        p_t = parse_frac(parts[0])
        d_t = parse_frac(parts[1])
        flags = parts[3] if len(parts) > 3 else ""
        if p_t is not None:
            pts_list.append(p_t)
            if "K" in flags:
                keyframe_pts.append(p_t)
        if d_t is not None:
            if prev_dts is not None and d_t < prev_dts - 1e-6:
                dts_non_monotonic += 1
            prev_dts = d_t
        if p_t is not None and d_t is not None and abs(p_t - d_t) > 1e-4:
            b_frames_seen = True

    pts_sorted = sorted(pts_list)
    dup_pts_count = sum(1 for i in range(len(pts_sorted) - 1) if abs(pts_sorted[i + 1] - pts_sorted[i]) <= 1e-6)
    deltas = [pts_sorted[i + 1] - pts_sorted[i] for i in range(len(pts_sorted) - 1) if pts_sorted[i + 1] > pts_sorted[i] + 1e-6]
    min_d = min(deltas) if deltas else None
    max_d = max(deltas) if deltas else None
    spread = (max_d - min_d) if (min_d is not None and max_d is not None) else 0.0

    # MKV / WebM 1/1000 timebase quantization Clean Trap.
    is_mkv_1ms = (time_base == "1/1000") and spread <= 0.0021
    fps_rel_diff = (abs(r_fps - avg_fps) / r_fps) if (r_fps and avg_fps and r_fps > 0) else 0.0
    if is_mkv_1ms and fps_rel_diff <= 0.005:
        vfr_status = "cfr_mkv_1ms_quantized"
    elif fps_rel_diff > 0.005 or spread > 0.0025:
        vfr_status = "vfr"
    else:
        vfr_status = "cfr"

    max_gop_s = None
    if len(keyframe_pts) >= 2:
        k_sorted = sorted(keyframe_pts)
        max_gop_s = max(k_sorted[i + 1] - k_sorted[i] for i in range(len(k_sorted) - 1))

    return {
        "packet_count": len(pts_list),
        "vfr_status": vfr_status,
        "min_delta_s": round(min_d, 6) if min_d is not None else None,
        "max_delta_s": round(max_d, 6) if max_d is not None else None,
        "delta_spread_s": round(spread, 6),
        "dup_pts_count": dup_pts_count,
        "dts_non_monotonic": dts_non_monotonic,
        "has_b_frames_packets": b_frames_seen,
        "max_gop_s": round(max_gop_s, 3) if max_gop_s is not None else None,
    }


def _displaymatrix_is_flipped(matrix_text: str) -> bool:
    """Detect horizontal or vertical mirror flip from FFprobe's 3x3 Display Matrix (negative upper-left 2x2 determinant)."""
    rows: list[list[float]] = []
    for line in (matrix_text or "").splitlines():
        m = re.match(r"^\s*\d+:\s*([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)\s+([+-]?\d+(?:\.\d+)?)", line)
        if m:
            rows.append([float(m.group(1)), float(m.group(2)), float(m.group(3))])
    if len(rows) >= 2:
        det = rows[0][0] * rows[1][1] - rows[0][1] * rows[1][0]
        return det < -1e-6
    return False


def probe_audio_hygiene(ffmpeg: str, path: str, channels: int, duration_s: float, stream_index: int = 0) -> dict[str, Any]:
    """Single-decode read-only audio probe (astats + ebur128 + silencedetect + volumedetect; aphasemeter on stereo)."""
    ebur_opts = "ebur128=peak=true:framelog=quiet:dualmono=true" if channels == 1 else "ebur128=peak=true:framelog=quiet"
    # volumedetect MUST be last because it forces s16 downstream.
    af_a = f"astats=metadata=0:reset=0,{ebur_opts},silencedetect=noise=-50dB:d=0.5:mono=1,volumedetect"
    ff_in = local_ffmpeg_input_path(path)
    cmd_a = [
        ffmpeg, "-nostdin", "-hide_banner", "-nostats",
        *safe_ffmpeg_input_flags(False),
        "-i", ff_in, "-vn", "-map", f"0:a:{stream_index}", "-map_metadata", "-1", "-af", af_a, "-f", "null", "-",
    ]
    res_a = _run(cmd_a, timeout=180)
    if res_a.returncode != 0:
        return {
            "stream_index": stream_index,
            "probe_error": (res_a.stderr or f"ffmpeg audio probe exited {res_a.returncode}").strip()[:200],
            "phase_probe_error": None,
            "integrated_lufs": None,
            "lra_lu": None,
            "true_peak_dbtp": None,
            "max_volume_dbfs": None,
            "mean_volume_dbfs": None,
            "dc_offset": None,
            "flat_factor": None,
            "num_nans": 0.0,
            "num_infs": 0.0,
            "channel_rms_db": [],
            "channel_peaks_db": [],
            "dead_channels": [],
            "all_silent": False,
            "lr_imbalance_db": None,
            "out_of_phase_spans": 0,
        }
    raw_a = (res_a.stderr or "") + "\n" + (res_a.stdout or "")
    log_a = ffmpeg_post_output_log(raw_a)
    probe_error = None

    # Filter-anchored extraction prevents untrusted container metadata from injecting fake filter metrics.
    astats_lines = [
        re.sub(r"^\[(?:Parsed_)?astats(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", "", ln)
        for ln in log_a.splitlines()
        if re.match(r"^\[(?:Parsed_)?astats(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", ln)
    ]
    astats_text = "\n".join(astats_lines)

    vol_lines = [
        re.sub(r"^\[(?:Parsed_)?volumedetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", "", ln)
        for ln in log_a.splitlines()
        if re.match(r"^\[(?:Parsed_)?volumedetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", ln)
    ]
    vol_text = "\n".join(vol_lines)

    silence_lines = [
        re.sub(r"^\[(?:Parsed_)?silencedetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", "", ln)
        for ln in log_a.splitlines()
        if re.match(r"^\[(?:Parsed_)?silencedetect(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*", ln)
    ]
    silence_text = "\n".join(silence_lines)

    # Extract last EBU R128 Summary block starting at [Parsed_ebur128_... @ 0x...] Summary:
    ebur_blk = ""
    ebur_hdrs = list(re.finditer(r"^\[(?:Parsed_)?ebur128(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*Summary:", log_a, re.M))
    if ebur_hdrs:
        tail = log_a[ebur_hdrs[-1].end():]
        stop = re.search(r"^\[", tail, re.M)
        ebur_blk = tail[:stop.start()] if stop else tail

    def _last_float(pattern: str, text: str) -> float | None:
        matches = re.findall(pattern, text, re.M)
        if not matches:
            return None
        raw = matches[-1]
        if raw.lower() in ("-inf", "inf", "nan"):
            return float(raw)
        try:
            return float(raw)
        except ValueError:
            return None

    integrated_lufs = _last_float(r"^\s*I:\s*([+-]?\d+(?:\.\d+)?|-?inf)\s+LUFS", ebur_blk)
    lra_lu = _last_float(r"^\s*LRA:\s*([+-]?\d+(?:\.\d+)?)\s+LU", ebur_blk)
    true_peak_dbtp = _last_float(r"^\s*Peak:\s*([+-]?\d+(?:\.\d+)?|-?inf)\s+dBFS", ebur_blk)
    max_volume = _last_float(r"^max_volume:\s*([+-]?\d+(?:\.\d+)?|-?inf)\s+dB", vol_text)
    mean_volume = _last_float(r"^mean_volume:\s*([+-]?\d+(?:\.\d+)?|-?inf)\s+dB", vol_text)

    # Parse Overall astats as FLOAT (prevents int("0.500000") == 0 NaN miss!).
    overall_idx = astats_text.rfind("Overall")
    overall_blk = astats_text[overall_idx:] if overall_idx != -1 else astats_text
    dc_offset = _last_float(r"^DC offset:\s*([+-]?\d+(?:\.\d+)?)", overall_blk)
    flat_factor = _last_float(r"^Flat factor:\s*([+-]?\d+(?:\.\d+)?)", overall_blk)
    num_nans = _last_float(r"^Number of NaNs:\s*([+-]?\d+(?:\.\d+)?)", overall_blk) or 0.0
    num_infs = _last_float(r"^Number of Infs:\s*([+-]?\d+(?:\.\d+)?)", overall_blk) or 0.0

    # Per-channel RMS & peak from astats (channels 1..N in astats header).
    ch_peaks: list[float] = []
    ch_rms: list[float] = []
    for seg in re.split(r"^Channel:\s*\d+", astats_text, flags=re.M)[1:]:
        if "Overall" in seg:
            seg = seg.split("Overall", 1)[0]
        pk = _last_float(r"^Peak level dB:\s*([+-]?\d+(?:\.\d+)?|-?inf)", seg)
        rm = _last_float(r"^RMS level dB:\s*([+-]?\d+(?:\.\d+)?|-?inf)", seg)
        if pk is not None:
            ch_peaks.append(pk)
        if rm is not None:
            ch_rms.append(rm)

    # 0-indexed channel silence spans from silencedetect=mono=1
    ch_silence_s: dict[int, float] = {}
    for m in re.finditer(r"channel:\s*(\d+)\s*\|\s*silence_end:.*?silence_duration:\s*([\d.]+)", silence_text):
        ch_idx = int(m.group(1))
        ch_silence_s[ch_idx] = ch_silence_s.get(ch_idx, 0.0) + float(m.group(2))
    # Handle open-ended silence_start with no silence_end (channel silent to EOF)
    for m in re.finditer(r"channel:\s*(\d+)\s*\|\s*silence_start:\s*([\d.]+)", silence_text):
        ch_idx = int(m.group(1))
        st = float(m.group(2))
        if ch_idx not in ch_silence_s and duration_s > 0:
            ch_silence_s[ch_idx] = max(0.0, duration_s - st)

    # Pass B: aphasemeter on stereo only (filter-anchored `out_phase_start:` token!)
    out_of_phase_spans = 0
    phase_probe_error = None
    if channels == 2:
        cmd_b = [
            ffmpeg, "-nostdin", "-hide_banner", "-nostats",
            *safe_ffmpeg_input_flags(False),
            "-i", ff_in, "-vn", "-map", f"0:a:{stream_index}", "-map_metadata", "-1",
            "-af", "aphasemeter=video=0:phasing=1:angle=170:duration=1.0",
            "-f", "null", "-",
        ]
        res_b = _run(cmd_b, timeout=120)
        if res_b.returncode != 0:
            phase_probe_error = (res_b.stderr or f"aphasemeter exited {res_b.returncode}").strip()[:200]
        log_b = ffmpeg_post_output_log((res_b.stderr or "") + "\n" + (res_b.stdout or ""))
        out_of_phase_spans = len(re.findall(
            r"^\[(?:Parsed_)?aphasemeter(?:_\d+)?\s+@\s+0x[0-9a-fA-F]+\]\s*out_phase_start:",
            log_b,
            re.M,
        ))

    dead_channels: list[int] = []
    all_silent = False
    lr_imbalance_db: float | None = None
    if len(ch_rms) >= 2:
        finite_rms = [r for r in ch_rms if math.isfinite(r)]
        max_rms = max(finite_rms) if finite_rms else -120.0
        if max_rms <= -60.0 and (integrated_lufs is None or not math.isfinite(integrated_lufs) or integrated_lufs < -60.0):
            all_silent = True
        for idx, r in enumerate(ch_rms):
            if max_rms > -40.0 and (not math.isfinite(r) or r < -70.0):
                dead_channels.append(idx)
        if math.isfinite(ch_rms[0]) and math.isfinite(ch_rms[1]):
            lr_imbalance_db = round(abs(ch_rms[0] - ch_rms[1]), 2)
    elif len(ch_rms) == 1:
        if not math.isfinite(ch_rms[0]) or ch_rms[0] <= -60.0:
            all_silent = True
    elif channels == 2 and duration_s > 1.0:
        for ch_idx, sdur in ch_silence_s.items():
            other = 1 - ch_idx
            if sdur >= 0.9 * duration_s and ch_silence_s.get(other, 0.0) < 0.5 * duration_s:
                dead_channels.append(ch_idx)
        if len(ch_silence_s) == 2 and all(sdur >= 0.95 * duration_s for sdur in ch_silence_s.values()):
            all_silent = True

    return {
        "stream_index": stream_index,
        "probe_error": probe_error,
        "phase_probe_error": phase_probe_error,
        "integrated_lufs": integrated_lufs,
        "lra_lu": lra_lu,
        "true_peak_dbtp": true_peak_dbtp,
        "max_volume_dbfs": max_volume,
        "mean_volume_dbfs": mean_volume,
        "dc_offset": dc_offset,
        "flat_factor": flat_factor,
        "num_nans": num_nans,
        "num_infs": num_infs,
        "channel_rms_db": ch_rms,
        "channel_peaks_db": ch_peaks,
        "dead_channels": dead_channels,
        "all_silent": all_silent,
        "lr_imbalance_db": lr_imbalance_db,
        "out_of_phase_spans": out_of_phase_spans,
    }


def run_probe(paths: list[str], check_audio: bool = True, check_packets: bool = True) -> dict[str, Any]:
    """Hardened pre-flight media probe with security, container, VFR, color, and audio checks."""
    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe:
        return {
            "status": "COULD_NOT_LOOK",
            "reason": "ffprobe not found in PATH",
            "files": [],
            "findings": [],
            "media_stop": True,
        }

    results: list[dict[str, Any]] = []
    all_findings: list[dict[str, Any]] = []
    media_stop = False

    for path in paths:
        entry: dict[str, Any] = {"path": path, "exists": os.path.exists(path), "findings": []}
        if not os.path.exists(path):
            f = {"code": "FILE_NOT_FOUND", "severity": "blocker", "file": path, "detail": f"File not found: {path}"}
            entry["findings"].append(f)
            all_findings.append(f)
            media_stop = True
            results.append(entry)
            continue

        # Filename prompt-injection check
        for f in lint_untrusted_text(os.path.basename(path), source=f"filename:{path}"):
            f["file"] = path
            entry["findings"].append(f)
            all_findings.append(f)
            if f["severity"] == "blocker":
                media_stop = True

        # Pre-probe JPEG XL magic blocker
        if check_jxl_magic(path):
            f = {
                "code": "BLOCKED_JXL_MAGIC",
                "severity": "blocker",
                "file": path,
                "detail": "File starts with JPEG XL magic bytes; blocked before invoking ffprobe/ffmpeg",
            }
            entry["findings"].append(f)
            all_findings.append(f)
            media_stop = True
            results.append(entry)
            continue

        entry["size_bytes"] = os.path.getsize(path)
        entry["sha256"] = sha256_file(path)
        bmff = parse_iso_bmff(path)
        entry["container"] = bmff

        cmd = [
            ffprobe, "-v", "error",
            *safe_ffmpeg_input_flags(False),
            "-print_format", "json",
            "-show_format", "-show_streams", "-show_chapters",
            "-i", local_ffmpeg_input_path(path),
        ]
        res = _run(cmd, timeout=60)
        if res.returncode != 0:
            f = {
                "code": "FFPROBE_FAILED",
                "severity": "blocker",
                "file": path,
                "detail": (res.stderr or "ffprobe failed").strip()[:240],
            }
            entry["findings"].append(f)
            all_findings.append(f)
            media_stop = True
            results.append(entry)
            continue

        try:
            data = json.loads(res.stdout or "{}")
        except json.JSONDecodeError as exc:
            f = {
                "code": "FFPROBE_FAILED",
                "severity": "blocker",
                "file": path,
                "detail": f"ffprobe returned non-JSON output: {exc}",
            }
            entry["findings"].append(f)
            all_findings.append(f)
            media_stop = True
            results.append(entry)
            continue
        fmt = data.get("format") or {}
        streams = data.get("streams") or []
        chapters = data.get("chapters") or []

        # Scan untrusted container, stream, and chapter metadata for prompt injection & secrets.
        meta_blobs: list[tuple[str, str]] = []
        for k, v in (fmt.get("tags") or {}).items():
            meta_blobs.append((f"format.tags.{k}", str(v)))
        for idx, st in enumerate(streams):
            for k, v in (st.get("tags") or {}).items():
                meta_blobs.append((f"stream[{idx}].tags.{k}", str(v)))
        for idx, ch in enumerate(chapters):
            for k, v in (ch.get("tags") or {}).items():
                meta_blobs.append((f"chapter[{idx}].tags.{k}", str(v)))

        for src_label, val in meta_blobs:
            for f in lint_untrusted_text(val, source=src_label) + scan_secrets_pii(val, source=src_label):
                f["file"] = path
                entry["findings"].append(f)
                all_findings.append(f)
                if f["severity"] == "blocker":
                    media_stop = True

        # Select primary moving video stream (uppercase V:0 semantics: exclude attached_pic == 1).
        v_streams = [s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")]
        a_streams = [s for s in streams if s.get("codec_type") == "audio"]
        fmt_dur = parse_frac(fmt.get("duration")) or 0.0
        entry["duration_s"] = round(fmt_dur, 4)
        entry["video_stream_count"] = len(v_streams)
        entry["audio_stream_count"] = len(a_streams)

        if v_streams:
            vs = v_streams[0]
            w = int(vs.get("width") or 0)
            h = int(vs.get("height") or 0)
            r_fps = parse_frac(vs.get("r_frame_rate"))
            avg_fps = parse_frac(vs.get("avg_frame_rate"))
            sar = vs.get("sample_aspect_ratio") or "1:1"
            pix_fmt = vs.get("pix_fmt") or "unknown"
            c_prim = vs.get("color_primaries") or "unknown"
            c_trc = vs.get("color_transfer") or "unknown"
            c_spc = vs.get("color_space") or "unknown"
            c_rng = vs.get("color_range") or "unknown"
            v_dur = parse_frac(vs.get("duration")) or fmt_dur
            v_start = parse_frac(vs.get("start_time")) or 0.0

            rotation = 0.0
            has_flip = False
            has_dovi = False
            for sd in vs.get("side_data_list") or []:
                if "rotation" in sd:
                    try:
                        rotation = float(sd["rotation"])
                    except (TypeError, ValueError):
                        pass
                if "displaymatrix" in sd and _displaymatrix_is_flipped(str(sd["displaymatrix"])):
                    has_flip = True
                sd_type = str(sd.get("side_data_type") or "")
                if "DOVI" in sd_type or "Dolby Vision" in sd_type:
                    has_dovi = True
            if rotation == 0.0 and (vs.get("tags") or {}).get("rotate"):
                try:
                    rotation = float(vs["tags"]["rotate"])
                except ValueError:
                    pass

            is_hdr = c_trc in ("smpte2084", "arib-std-b67") or has_dovi
            v_info: dict[str, Any] = {
                "codec": vs.get("codec_name"),
                "profile": vs.get("profile"),
                "codec_tag": vs.get("codec_tag_string"),
                "width": w,
                "height": h,
                "pix_fmt": pix_fmt,
                "sar": sar,
                "r_fps": round(r_fps, 4) if r_fps else None,
                "avg_fps": round(avg_fps, 4) if avg_fps else None,
                "time_base": vs.get("time_base"),
                "duration_s": round(v_dur, 4),
                "start_time_s": round(v_start, 4),
                "rotation_deg": rotation,
                "display_flipped": has_flip,
                "color": {
                    "primaries": c_prim,
                    "transfer": c_trc,
                    "space": c_spc,
                    "range": c_rng,
                    "is_hdr": is_hdr,
                    "has_dovi": has_dovi,
                },
            }

            if check_packets:
                pkt = _probe_packets_vfr(ffprobe, path, r_fps, avg_fps, vs.get("time_base"))
                v_info["packets"] = pkt
                if pkt["vfr_status"] in ("timeout", "unknown"):
                    f = {
                        "code": "PACKET_PROBE_FAILED",
                        "severity": "blocker",
                        "file": path,
                        "detail": f"Packet/VFR probe did not complete (status={pkt['vfr_status']}: {pkt.get('error') or 'unknown error'})",
                    }
                    entry["findings"].append(f)
                    all_findings.append(f)
                    media_stop = True
                elif pkt["vfr_status"] == "vfr":
                    f = {
                        "code": "SOURCE_VFR_DETECTED",
                        "severity": "high",
                        "file": path,
                        "detail": f"Variable Frame Rate detected (r_fps={v_info['r_fps']}, avg_fps={v_info['avg_fps']}, PTS spread={pkt['delta_spread_s']}s); conform to CFR before cutting",
                    }
                    entry["findings"].append(f)
                    all_findings.append(f)
                    media_stop = True
                if pkt["dts_non_monotonic"] > 0:
                    f = {
                        "code": "DTS_NON_MONOTONIC",
                        "severity": "blocker",
                        "file": path,
                        "detail": f"Detected {pkt['dts_non_monotonic']} non-monotonic DTS packets",
                    }
                    entry["findings"].append(f)
                    all_findings.append(f)
                    media_stop = True

            if abs(rotation) > 0.1:
                f = {
                    "code": "DISPLAY_MATRIX_ROTATION",
                    "severity": "high",
                    "file": path,
                    "detail": f"Stream carries {rotation}° Display Matrix rotation; let FFmpeg -autorotate bake upright (never add transpose without -noautorotate)",
                }
                entry["findings"].append(f)
                all_findings.append(f)
            if has_flip:
                f = {
                    "code": "DISPLAY_MATRIX_FLIP",
                    "severity": "high",
                    "file": path,
                    "detail": "Stream carries Display Matrix horizontal/vertical mirror flip; bake upright via -autorotate during conform",
                }
                entry["findings"].append(f)
                all_findings.append(f)
            if (w % 2) != 0 or (h % 2) != 0:
                f = {"code": "ODD_DIMENSIONS", "severity": "high", "file": path, "detail": f"Odd video dimensions {w}x{h} will fail yuv420p encoding"}
                entry["findings"].append(f)
                all_findings.append(f)
            if sar not in ("1:1", "0:1", "N/A"):
                f = {"code": "NON_SQUARE_SAR", "severity": "medium", "file": path, "detail": f"Non-square SAR {sar}; normalize with scale='trunc(iw*sar/2)*2:trunc(ih/2)*2',setsar=1"}
                entry["findings"].append(f)
                all_findings.append(f)
            if pix_fmt != "yuv420p":
                f = {
                    "code": "NON_YUV420P_SOURCE",
                    "severity": "high",
                    "file": path,
                    "detail": f"Source pix_fmt is {pix_fmt}; convert explicitly to limited-range yuv420p on public SDR exports (zscale + setparams)",
                }
                entry["findings"].append(f)
                all_findings.append(f)
            if c_rng == "pc" and not is_hdr:
                f = {
                    "code": "FULL_RANGE_COLOR_SOURCE",
                    "severity": "high",
                    "file": path,
                    "detail": "Source uses full-range (pc) luma; convert explicitly to limited/tv range with zscale=rin=full:r=limited",
                }
                entry["findings"].append(f)
                all_findings.append(f)
            if is_hdr:
                f = {
                    "code": "HDR_SOURCE_DETECTED",
                    "severity": "medium",
                    "file": path,
                    "detail": f"HDR transfer ({c_trc}, dovi={has_dovi}) detected; route through zscale+tonemap (desat=0) for SDR delivery",
                }
                entry["findings"].append(f)
                all_findings.append(f)
            if c_spc == "unknown" or c_prim == "unknown" or c_trc == "unknown":
                f = {
                    "code": "UNTAGGED_COLOR_SPACE",
                    "severity": "high",
                    "file": path,
                    "detail": f"Source color tags incomplete (primaries={c_prim}, transfer={c_trc}, space={c_spc}); pass explicit min=/rin= to zscale (bare zscale=m=709 crashes on untagged inputs)",
                }
                entry["findings"].append(f)
                all_findings.append(f)
            entry["video"] = v_info

        if a_streams:
            if len(a_streams) > 1:
                f = {
                    "code": "MULTI_AUDIO_STREAMS",
                    "severity": "medium",
                    "file": path,
                    "detail": f"Source has {len(a_streams)} audio streams; map explicitly so secondary mic tracks are not dropped",
                }
                entry["findings"].append(f)
                all_findings.append(f)

            audio_infos: list[dict[str, Any]] = []
            for a_idx, aus in enumerate(a_streams):
                ch = int(aus.get("channels") or 0)
                sr = int(aus.get("sample_rate") or 0)
                a_dur = parse_frac(aus.get("duration")) or fmt_dur
                a_start = parse_frac(aus.get("start_time")) or 0.0
                a_info: dict[str, Any] = {
                    "stream_index": a_idx,
                    "codec": aus.get("codec_name"),
                    "profile": aus.get("profile"),
                    "sample_rate": sr,
                    "channels": ch,
                    "duration_s": round(a_dur, 4),
                    "start_time_s": round(a_start, 4),
                }
                t_label = f" (track 0:a:{a_idx})" if len(a_streams) > 1 else ""
                if check_audio and ffmpeg and ch > 0:
                    hyg = probe_audio_hygiene(ffmpeg, path, ch, a_dur, stream_index=a_idx)
                    a_info["hygiene"] = hyg
                    if hyg.get("probe_error") or hyg.get("phase_probe_error"):
                        err_msg = hyg.get("probe_error") or hyg.get("phase_probe_error")
                        f = {"code": "AUDIO_PROBE_FAILED", "severity": "blocker", "file": path, "detail": f"Audio hygiene probe failed{t_label}: {err_msg}"}
                        entry["findings"].append(f)
                        all_findings.append(f)
                        media_stop = True
                    if hyg["num_nans"] > 0.0 or hyg["num_infs"] > 0.0:
                        f = {"code": "AUDIO_NAN_INF", "severity": "blocker", "file": path, "detail": f"Audio{t_label} contains NaNs={hyg['num_nans']} / Infs={hyg['num_infs']}"}
                        entry["findings"].append(f)
                        all_findings.append(f)
                        media_stop = True
                    if hyg.get("all_silent"):
                        f = {"code": "AUDIO_ALL_SILENT", "severity": "high", "file": path, "detail": f"Audio stream{t_label} is completely silent (<= -60 dBFS)"}
                        entry["findings"].append(f)
                        all_findings.append(f)
                    if hyg["dead_channels"]:
                        live_ch = next((i for i in range(ch) if i not in hyg["dead_channels"]), None)
                        if ch == 2 and live_ch is not None:
                            pan_fix = f"pan=stereo|c0=c{live_ch}|c1=c{live_ch}"
                        elif live_ch is not None:
                            pan_fix = f"clone live channel c{live_ch} onto dead channel(s)"
                        else:
                            pan_fix = "replace/re-record silent audio track"
                        f = {
                            "code": "AUDIO_DEAD_CHANNEL",
                            "severity": "blocker",
                            "file": path,
                            "detail": f"Dead audio channel(s) {hyg['dead_channels']}{t_label} (0-indexed); repair with {pan_fix} before mixing",
                        }
                        entry["findings"].append(f)
                        all_findings.append(f)
                        media_stop = True
                    elif hyg["lr_imbalance_db"] is not None and hyg["lr_imbalance_db"] > 6.0:
                        f = {"code": "AUDIO_LR_IMBALANCE", "severity": "medium", "file": path, "detail": f"Stereo L/R RMS imbalance {hyg['lr_imbalance_db']} dB (>6 dB){t_label}"}
                        entry["findings"].append(f)
                        all_findings.append(f)
                    if hyg["out_of_phase_spans"] > 0:
                        f = {
                            "code": "AUDIO_PHASE_INVERTED",
                            "severity": "blocker",
                            "file": path,
                            "detail": f"Detected {hyg['out_of_phase_spans']} out-of-phase stereo span(s){t_label}; never downmix with -ac 1 before inverting one channel",
                        }
                        entry["findings"].append(f)
                        all_findings.append(f)
                        media_stop = True
                    if hyg["dc_offset"] is not None and abs(hyg["dc_offset"]) > 0.010:
                        f = {"code": "AUDIO_DC_OFFSET", "severity": "high", "file": path, "detail": f"DC offset {hyg['dc_offset']:.5f}{t_label} exceeds 0.010; fix with asubcut=cutoff=20:order=4"}
                        entry["findings"].append(f)
                        all_findings.append(f)
                    tp_val = hyg.get("true_peak_dbtp")
                    tp_clipped = tp_val is not None and math.isfinite(tp_val) and tp_val > 0.0
                    flat_clipped = (hyg["flat_factor"] or 0.0) > 0.0 and hyg["max_volume_dbfs"] is not None and hyg["max_volume_dbfs"] >= -3.0
                    if flat_clipped or tp_clipped:
                        f = {
                            "code": "AUDIO_HARD_CLIPPING",
                            "severity": "high",
                            "file": path,
                            "detail": f"Hard clipping / inter-sample overload detected{t_label} (max={hyg['max_volume_dbfs']} dBFS, true_peak={tp_val} dBTP, Flat factor={hyg['flat_factor']})",
                        }
                        entry["findings"].append(f)
                        all_findings.append(f)
                audio_infos.append(a_info)
            entry["audio"] = audio_infos[0]
            if len(audio_infos) > 1:
                entry["audio_streams"] = audio_infos

        if bmff.get("has_c2pa_box"):
            f = {
                "code": "UPSTREAM_C2PA_PRESENT",
                "severity": "info",
                "file": path,
                "detail": "Upstream C2PA box detected; FFmpeg re-muxing/re-encoding will strip it (extract ingredient & re-sign with c2patool or log manual disclosure)",
            }
            entry["findings"].append(f)
            all_findings.append(f)

        results.append(entry)

    return {
        "status": "OK",
        "files": results,
        "findings": all_findings,
        "media_stop": media_stop,
        "counts": {
            "blocker": sum(1 for f in all_findings if f["severity"] == "blocker"),
            "high": sum(1 for f in all_findings if f["severity"] == "high"),
            "medium": sum(1 for f in all_findings if f["severity"] == "medium"),
            "low": sum(1 for f in all_findings if f["severity"] == "low"),
            "info": sum(1 for f in all_findings if f["severity"] == "info"),
        },
    }
