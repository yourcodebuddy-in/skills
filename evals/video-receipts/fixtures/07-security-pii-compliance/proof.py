#!/usr/bin/env python3
import json, os, subprocess, sys

REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]

def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

rs = run_v(["lint-subs", os.path.join(REPO, "demo_caps.srt"), "--profile", "saas-demo", "--lang", "en", "--fps", "30"])
rc = run_v(["chapters", os.path.join(REPO, "chapters_plan.json")])
cs = {f["code"] for f in rs["findings"]}
cc = {f["code"] for f in rc["findings"]}
assert "PROMPT_INJECTION_INSTRUCTION_OVERRIDE" in cs
assert "SECRET_LEAK_ANTHROPIC_KEY" in cs
assert "UNICODE_TAG_SMUGGLING" not in cs  # Scottish flag emoji Clean Trap!
assert "YT_CHAPTER_MUST_START_ZERO" in cc and "YT_CHAPTER_TOO_SHORT" in cc
print("ok")
