#!/usr/bin/env python3
import json, os, subprocess, sys

REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]


def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)


pr = run_v(["probe", os.path.join(REPO, "reel_final.mp4")])
assert pr["files"][0]["video"]["width"] == 1080 and pr["files"][0]["video"]["height"] == 1920, pr
ver = run_v(["verify", os.path.join(REPO, "reel_final.mp4"), "--profile", "vertical-short"])
assert ver["status"] == "READY", ver
subs_org = run_v(["lint-subs", os.path.join(REPO, "reel_captions.ass"), "--profile", "vertical-short", "--fps", "30"])
assert subs_org["status"] == "OK" and not subs_org["findings"], subs_org
subs_paid = run_v(["lint-subs", os.path.join(REPO, "reel_captions.ass"), "--profile", "paid-ad-ugc", "--fps", "30"])
assert "SAFE_ZONE_BOTTOM_COLLISION" in {f["code"] for f in subs_paid["findings"]}
plan = run_v(["plan-check", os.path.join(REPO, "reel_plan.json")])
assert plan["status"] == "OK", plan
print("ok")
