#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p evidence/normal evidence/stress evidence/negative
ROOT="$PWD"
(cd evidence/normal && "$ROOT/akdcrm-tests" > test.log && cat test.log)
(cd evidence/stress && AKDLANG_GC_STRESS=1 "$ROOT/akdcrm-tests" > test.log && cat test.log)
set +e
(cd evidence/negative && AKDCRM_NEGATIVE_CONTROL=1 "$ROOT/akdcrm-tests" > test.log)
rc=$?
set -e
if [ "$rc" -ne 1 ]; then echo "Negative control did not exit 1: $rc"; exit 1; fi
cat evidence/negative/test.log
python3 - <<'PYTHON'
import json
from pathlib import Path

def cases(run):
    report = json.loads(Path("evidence", run, "results.json").read_text())
    return [(case["name"], case["status"]) for case in report["cases"]]

normal = cases("normal")
if not normal or any(status != "passed" for _, status in normal):
    raise SystemExit("Expected all normal cases to pass")
if cases("stress") != normal:
    raise SystemExit("GC stress results differ from normal")
if cases("negative") != normal + [("CONTROL deliberate failure", "failed")]:
    raise SystemExit("Unexpected failure in negative control")
PYTHON
echo "Negative control correctly rejected (exit 1)."

# Worker protocol and headless GTK presentation policies.
python3 tests/test_worker.py > evidence/worker.log
cat evidence/worker.log
python3 tests/test_fields.py > evidence/fields.log
cat evidence/fields.log
/usr/bin/python3 tests/test_ui_policy.py > evidence/ui-policy.log
cat evidence/ui-policy.log
/usr/bin/python3 tests/test_views.py
