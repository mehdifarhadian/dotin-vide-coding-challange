"""Run run.sh on samples/ and tests/cases/ and compare with expected.json exactly."""
import glob
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pairs = [(f, f.replace("-feed.json", "-expected.json")) for f in sorted(glob.glob(ROOT + "/samples/*-feed.json"))]
pairs += [(d + "/feed.json", d + "/expected.json") for d in sorted(glob.glob(ROOT + "/tests/cases/*"))]
bad = 0
for feed, exp in pairs:
    with tempfile.TemporaryDirectory() as out:
        subprocess.run(["bash", "run.sh", feed, out], check=True, cwd=ROOT)
        got = json.load(open(out + "/result.json", encoding="utf-8"))
    ok = got == json.load(open(exp, encoding="utf-8"))
    bad += not ok
    print("PASS" if ok else "FAIL", os.path.relpath(feed, ROOT))
sys.exit(1 if bad else 0)
