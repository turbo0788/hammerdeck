# PlayForge — custom gaming image built on Bazzite
# Build scripts live in a throwaway stage so they don't end up in the final image
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files

### BASE IMAGE
## bazzite-deck = boots straight into Steam Gamemode (SteamOS-style).
## Pick the one that matches the hardware:
##   AMD / Intel GPUs ........ ghcr.io/ublue-os/bazzite-deck:stable
##   Newer NVIDIA (RTX/GTX16+) ghcr.io/ublue-os/bazzite-deck-nvidia:stable
##   Desktop-first (no auto Gamemode): ghcr.io/ublue-os/bazzite:stable
## Use :testing instead of :stable to get Bazzite's newer builds first.
FROM ghcr.io/ublue-os/bazzite-deck:stable

### MODIFICATIONS
## All changes happen in build_files/build.sh
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

### LINTING
RUN bootc container lint
