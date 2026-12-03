#!/bin/bash
# Installs every app in /usr/share/hammerdeck/flatpaks.list from Flathub.
# Runs at boot; skips quickly if the list hasn't changed since the last success.
set -uo pipefail

LIST=/usr/share/hammerdeck/flatpaks.list
STATE_DIR=/var/lib/hammerdeck
STAMP="$STATE_DIR/flatpaks.sha256"

mkdir -p "$STATE_DIR"

current_hash=$(sha256sum "$LIST" | cut -d' ' -f1)
if [[ -f "$STAMP" && "$(cat "$STAMP")" == "$current_hash" ]]; then
    echo "Flatpak list unchanged, nothing to do."
    exit 0
fi

flatpak remote-add --system --if-not-exists flathub \
    https://dl.flathub.org/repo/flathub.flatpakrepo

failed=0
while IFS= read -r app; do
    app="${app%%#*}"          # strip comments
    app="${app//[[:space:]]/}" # strip whitespace
    [[ -z "$app" ]] && continue

    if flatpak info --system "$app" >/dev/null 2>&1; then
        echo "Already installed: $app"
        continue
    fi

    echo "Installing: $app"
    if ! flatpak install --system --noninteractive -y flathub "$app"; then
        echo "FAILED to install: $app" >&2
        failed=1
    fi
done < "$LIST"

# Only mark done if everything worked, so failures retry next boot
if [[ $failed -eq 0 ]]; then
    echo "$current_hash" > "$STAMP"
fi
exit $failed
