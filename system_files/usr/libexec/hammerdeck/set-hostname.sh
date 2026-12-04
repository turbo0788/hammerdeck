#!/bin/bash
# One time only: if this machine still has Bazzite's default name, call it "hammerdeck".
# A name the user picked is never touched, and this never runs again after the first time.
set -u
STAMP=/var/lib/hammerdeck/hostname-done
[[ -f "$STAMP" ]] && exit 0
current="$(hostnamectl hostname --static 2>/dev/null || hostname)"
if [[ -z "$current" || "$current" == "bazzite" || "$current" == "localhost" || "$current" == "localhost.localdomain" ]]; then
    hostnamectl set-hostname hammerdeck
fi
mkdir -p "$(dirname "$STAMP")"
touch "$STAMP"
