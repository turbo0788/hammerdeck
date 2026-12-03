# HammerDeck — custom gaming image built on Bazzite
# Which Bazzite to build on. GitHub sets this per variant (see .github/workflows/build.yml):
#   hammerdeck        -> ghcr.io/ublue-os/bazzite-deck:stable         (AMD / Intel GPUs)
#   hammerdeck-nvidia -> ghcr.io/ublue-os/bazzite-deck-nvidia:stable  (NVIDIA GPUs)
ARG BASE_IMAGE=ghcr.io/ublue-os/bazzite-deck:stable

# Build scripts live in a throwaway stage so they don't end up in the final image
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files

### BASE IMAGE
FROM ${BASE_IMAGE}
ARG BASE_IMAGE

### MODIFICATIONS
## All changes happen in build_files/build.sh
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

### LINTING
RUN bootc container lint
