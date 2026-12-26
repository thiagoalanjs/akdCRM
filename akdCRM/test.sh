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
