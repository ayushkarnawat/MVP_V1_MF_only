#!/bin/sh
set -eu
destination=${UNIFOLIO_CRONTAB_SNAPSHOT:-/var/lib/unifolio/crontab.snapshot}
case "$destination" in /*) ;; *) echo 'Snapshot path must be absolute.' >&2; exit 2 ;; esac
mkdir -p "$(dirname "$destination")"
directory=$(CDPATH= cd "$(dirname "$destination")" && pwd -P)
destination="$directory/$(basename "$destination")"
temporary=$(mktemp "$destination.tmp.XXXXXX")
trap 'rm -f -- "$temporary"' EXIT
crontab -l >"$temporary"
printf '\n# UNIFOLIO_SNAPSHOT_AT=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" >>"$temporary"
chmod 0644 "$temporary"
mv -f -- "$temporary" "$destination"
