#!/bin/sh
set -eu
cd "$(dirname "$0")"
umask 077
mkdir -p data
: "${AKDCRM_DB:=$PWD/data/crm.sqlite}"
export AKDCRM_DB
exec /usr/bin/python3 native/ui.py
