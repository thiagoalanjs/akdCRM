#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${AKDLANGC:=akdlangc}"
"$AKDLANGC" worker.akdl -o akdcrm-worker
"$AKDLANGC" tests/test_crm.akdl -o akdcrm-tests
echo 'Build complete. Run ./run.sh or ./test.sh.'
