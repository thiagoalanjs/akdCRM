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
echo "Negative control correctly rejected (exit 1)."

# Worker protocol and headless GTK presentation policies.
python3 tests/test_worker.py > evidence/worker.log
cat evidence/worker.log
/usr/bin/python3 tests/test_ui_policy.py > evidence/ui-policy.log
cat evidence/ui-policy.log
