#!/bin/sh
# New, fictitious data set on every invocation; never overwrite the user's database.
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p data
demo=$(mktemp -d "$PWD/data/demo.XXXXXX")
export AKDCRM_DB="$demo/crm.sqlite"
export AKDCRM_DEMO=1
./akdcrm-worker init
./akdcrm-worker add-customer "Alice Morgan (demo)" "Northwind Design" "alice@example.org" "00000000000010"
./akdcrm-worker add-customer "Rafael Costa (demo)" "Studio Horizonte" "rafael@example.org" "00000000000011"
./akdcrm-worker add-customer "Marina Silva (demo)" "Aurora Digital" "marina@example.org" "00000000000012"
./akdcrm-worker add-customer "Samira Alves (demo)" "Orion Services" "samira@example.org" "00000000000013"
./akdcrm-worker add-deal 1 "Website redesign" 1850000
./akdcrm-worker add-deal 2 "Support contract" 640000
./akdcrm-worker add-deal 3 "Integration project" 1220000
./akdcrm-worker add-deal 4 "Discovery workshop" 320000
./akdcrm-worker move 1 1
./akdcrm-worker move 1 2
./akdcrm-worker move 2 1
./akdcrm-worker move 2 2
./akdcrm-worker move 2 3
./akdcrm-worker move 3 1
./akdcrm-worker move 4 4
./akdcrm-worker add-activity 1 "Review technical proposal" "$(($(date +%s)+86400))"
./akdcrm-worker add-activity 2 "Confirm kickoff" "$(($(date +%s)+172800))"
./akdcrm-worker add-activity 3 "Follow up on requirements" "$(($(date +%s)-3600))"
echo "Fictitious demo database: $AKDCRM_DB"
exec ./run.sh
