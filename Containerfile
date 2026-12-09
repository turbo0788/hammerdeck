# HammerDeck — custom gaming image built on Bazzite
# Which Bazzite to build on. GitHub sets this per variant (see .github/workflows/build.yml):
#   hammerdeck        -> ghcr.io/ublue-os/bazzite-deck:stable         (AMD / Intel GPUs)
#   hammerdeck-nvidia -> ghcr.io/ublue-os/bazzite-deck-nvidia:stable  (NVIDIA GPUs)
ARG BASE_IMAGE=ghcr.io/ublue-os/bazzite-deck:stable

# Build scripts live in a throwaway stage so they don't end up in the final image
FROM scratch AS ctx
COPY build_files /
COPY system_files /system_files

### SKYSCRAPER (the background game-art scraper, hammerdeck-scraper; not packaged in
### Fedora). Built on the same base so it links against the image's own Qt 6; only
### the program and its data files are copied into the image.
FROM ${BASE_IMAGE} AS skyscraper
ARG SKYSCRAPER_VERSION=3.21.2
ARG SKYSCRAPER_SHA256=a3d0dd06a92170f60533026857ec552f546dbfd2713d060b17ad91f4e680391b
RUN --mount=type=cache,dst=/var/cache \
    --mount=type=tmpfs,dst=/tmp \
    set -eux; \
    dnf5 -y install --setopt=install_weak_deps=False gcc-c++ make qt6-qtbase-devel libglvnd-devel; \
    cd /tmp; \
    curl -fsSL -o sky.tar.gz "https://github.com/Gemba/skyscraper/archive/refs/tags/${SKYSCRAPER_VERSION}.tar.gz"; \
    echo "${SKYSCRAPER_SHA256}  sky.tar.gz" | sha256sum -c -; \
    tar xf sky.tar.gz; cd "skyscraper-${SKYSCRAPER_VERSION}"; \
    PREFIX=/usr SYSCONFDIR=/usr/share qmake6 skyscraper.pro; \
    make -j"$(nproc)"; \
    make install INSTALL_ROOT=/out; \
    /out/usr/bin/Skyscraper --version || true

### BASE IMAGE
FROM ${BASE_IMAGE}
ARG BASE_IMAGE

COPY --from=skyscraper /out/usr/bin/Skyscraper /usr/bin/Skyscraper
COPY --from=skyscraper /out/usr/share/skyscraper /usr/share/skyscraper

### MODIFICATIONS
## All changes happen in build_files/build.sh
RUN --mount=type=bind,from=ctx,source=/,target=/ctx \
    --mount=type=cache,dst=/var/cache \
    --mount=type=cache,dst=/var/log \
    --mount=type=tmpfs,dst=/tmp \
    /ctx/build.sh

### LINTING
RUN bootc container lint
