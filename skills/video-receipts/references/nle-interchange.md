# Non-Destructive Edit Plans, Timeline Interchange & NLE Handoff

Use this manual for **NLE Handoff**, multi-turn revision workflows, validating `edit_plan.json`, FCPXML, Premiere XMEML, and OTIO via `video.py plan-check`, and handling CMX 3600 EDL and CapCut draft authoring constraints.

---

## 1. Canonical Intermediate Representation (`edit_plan.json`)

Never mutate raw footage or regenerate an entire timeline from prose on each revision turn. Author and patch a single rational-frame **`edit_plan.json`** guarded via **`video.py plan-check edit_plan.json --expected-sha256 <hash>`** (optimistic concurrency — never clobber manual human edits!):

```json
{
  "schema": "video_edit_plan/1.0",
  "sequence": {
    "name": "Episode_04_Cut",
    "rate_num": 30000,
    "rate_den": 1001,
    "drop_frame": true,
    "width": 1920,
    "height": 1080,
    "sample_rate": 48000,
    "tc_start_frames": 0
  },
  "assets": [
    {
      "id": "a_cam",
      "uri": "file:///abs/path/cam_a.mov",
      "sha256": "...",
      "duration_frames": 9000,
      "duration_samples": 14414400,
      "start_tc_frames": 0,
      "has_video": true,
      "has_audio": true
    }
  ],
  "tracks": [
    {
      "id": "V1",
      "kind": "video",
      "role": "primary_spine",
      "items": [
        {
          "id": "clip_01",
          "type": "clip",
          "asset_id": "a_cam",
          "link_group_id": "sync_01",
          "timeline_start_frames": 0,
          "duration_frames": 150,
          "source_in_frames": 30,
          "speed": { "num": 1, "den": 1 }
        },
        {
          "id": "tr_01",
          "type": "transition",
          "kind": "dissolve",
          "in_offset_frames": 8,
          "out_offset_frames": 8
        }
      ]
    }
  ],
  "captions": [
    { "id": "cap_01", "start_frames": 10, "end_frames": 90, "text": "Clean cut." }
  ],
  "markers": [
    { "id": "ch_01", "frame": 0, "kind": "chapter", "label": "Intro" }
  ]
}
```

- **7 Standard Tracks:** `V3` (motion overlays/titles), `V2` (B-roll), `V1` (primary A-roll spine — contiguous), `A1` (dialogue), `A2` (music), `A3` (SFX), `S1` (`captions[]`).
- **OTIO vs FFmpeg `xfade` Transition Semantics (do not conflate!):**
  - Default **`"overlap_mode": "otio_handle"`**: handle-borrowing dissolves preserve total timeline duration; `in_offset_frames` extends **previous** clip's tail handle (`prev.source_in + (prev.dur + in_offset) * prev.speed <= prev.asset_dur`) and `out_offset_frames` extends **next** clip's head handle (`next.source_in - out_offset * next.speed >= 0`).
  - FFmpeg **`"overlap_mode": "ffmpeg_xfade"`** (set on `sequence` or `"consumes_duration": true` on a transition): each `xfade` shortens the rendered timeline by `in_offset + out_offset` (or `duration_frames`), and `video.py chapters` automatically subtracts cumulative `xfade` overlaps from downstream YouTube chapter timestamps!
- **Audio-Only Asset Bounds:** Validate audio assets (`A2`/`A3`) against `duration_samples` (`ceil(frames * sample_rate * rate_den / rate_num)`), never skip audio assets because `duration_frames` is absent!
- **Speed-Aware J/L-Cut Sync Invariant:** Linked `V1` and `A1` clips sharing `link_group_id` MAY start/end on different frames (Clean Trap — do NOT require equal start/end!), provided source-to-timeline offset parity holds: `(a.source_in - a.timeline_start * a.speed) == (v.source_in - v.timeline_start * v.speed)`.

---

## 2. Rational Timecode & Fractional Frame Rate Math

Never accumulate clip durations in `float64` or milliseconds — float additions miss `>43%` of frames at `29.97/59.94` (first miss at frame 7) and treating `29.97` as `30` drifts `3.6 s/hr`.

- **Exact Super-Timebases:**
  - **Flicks:** `705,600,000 ticks/s` (exact integer division for 23.976, 24, 25, 29.97, 30, 50, 59.94, 60, 44.1 kHz, 48 kHz).
  - **Premiere `pproTicks`:** `254,016,000,000 ticks/s` (`= 360 × Flicks`).
  - **MPEG-TS `90,000 Hz`:** Does *not* evenly divide `23.976` or `59.94` — use `24000`/`30000`/`60000` track timescales on fractional NTSC MP4/MOV masters.
- **48 kHz PCM Cadences:** `24000/1001` = exact `2,002` samples/frame; `30000/1001` = 5-frame repeating cadence of `8,008` samples (`1602, 1601, 1602, 1602, 1601`).
- **SMPTE ST 12-1 Drop-Frame Rule:** Legal **ONLY** for `30000/1001` (drop frames `00, 01` when `sec == 0` and `min % 10 != 0`) and `60000/1001` (drop `00..03`). **Illegal** for `23.976`, `24`, `25`, `30`, `60`.

---

## 3. Cross-NLE Interchange Matrix & Fail-Loud Rules

**Universal lossless core across OTIO / FCPXML / XMEML:** Multi-track video/audio cuts, simple dissolves (with valid handles), constant speed, freeze frames, nested clips. Everything else (speed ramps, complex effects, keyframe Bezier handles, styled captions) fragments or drops — always **declare degraded/dropped features explicitly** on export rather than failing silently!

| Format | Native Targets | Critical Rules & Gotchas |
| --- | --- | --- |
| **Apple FCPXML** (`1.10–1.13`, `.fcpxmld`) | Final Cut Pro, DaVinci Resolve (**NEVER natively imported by Premiere**) | All-or-nothing DTD rejection: strict child ordering (`<adjust-transform>` before `<adjust-blend>`, no empty `ref=""`). Rational time strings `N/Ds` MUST land cleanly on `frameDuration` (`(t / fd).denominator == 1` — whole `"1s"` is **off-grid** on `23.976`/`29.97`!). Match Resolve's `01:00:00:00` `tcStart` or captions shift 1 hr. Retimed clips (`<timeMap>`) must scale bounds by speed. Generate directly from `edit_plan.json` (never use legacy `otio-fcpx-xml-adapter`, which drops transitions/effects and emits FCPXML 1.8). Validate with `xmllint --nonet --dtdvalid` if installed. |
| **Premiere FCP7 XML (`XMEML` v4/v5)** | Adobe Premiere, DaVinci Resolve | Set `<ntsc>TRUE</ntsc>` for `23.976/29.97/59.94` (omitting causes `3.6 s/hr` drift). `<pathurl>`: `file://localhost/...` with `&` encoded **once** as `%26` (raw `&` breaks XML; `%2526` causes Media Offline) and Windows drive colon `%3a`. **Audio gain is linear amplitude `10^(dB/20)`**, NOT dB (`0 dB = 1.0`, `-6 dB = 0.501187`, `-12 dB = 0.251189`, `+12 dB = 3.981072`). Clips abutting `<transitionitem>` MUST set `<start>`/`<end>` to `-1`. Keyframes `<when>` are source-clip frames (Clean Trap: `<when>` outside `[in, out]` on trimmed clips is legal!). Always use PCM WAV, never MP3 (encoder priming shifts sync). |
| **OpenTimelineIO (`.otio` / `.otioz`)** | Resolve (native), Premiere (partial), custom pipelines | `RationalTime.1` stores float64 (snap to rational grid on import); no ratified subtitle schema — always ship sidecar UTF-8 `.srt`; check zero `MissingReference` and valid `active_media_reference_key`. |
| **CMX 3600 EDL** | Emergency single-track conform only | Max 1 video track (`V1`), 4 audio ch, 999 events, 8-char reel names, NO frame-rate header (assumes 24p), NO paths/captions/keyframes/nesting. |
| **CapCut / JianYing Draft JSON** | CapCut Desktop (unofficial) | Microsecond integers (sub-µs drift on NTSC); validated by `video.py plan-check` for microsecond bounds/overlaps & secret/injection scans; `materials.texts[].content` is JSON-in-JSON; check/sync `Timelines/` subfolder (overwrites root JSON on open!); **strip PII** (`mac_address`/`device_id`) before sharing; warn that newer regional JianYing builds encrypt drafts. |

---

## 4. File-First Interchange vs. Live NLE Control

Prefer **file-first handoff** (rendered MP4 + `edit_plan.json` + `.srt`/`.vtt` + host-native FCPXML/XMEML/OTIO) over live GUI/MCP control whenever possible:
- **DaVinci Resolve:** Free editions restrict external/headless scripting while keeping native `.otio`/FCPXML/XMEML import ungated; Studio headless scripting still lacks razor-split, speed-ramp, and Fairlight keyframe APIs and hangs on modal dialogs.
- **Adobe Premiere & After Effects:** UXP/CEP bridges lack headless CLI and raw caption/track APIs; `aerender` hangs on modal alerts.
- **Final Cut Pro & CapCut:** Zero official live timeline-mutation API (file import only).
- **Rule:** When a live NLE MCP/bridge is requested, confirm the host is open/idle, never overwrite an existing project without backup, and validate the exported deliverable with `video.py verify`.
