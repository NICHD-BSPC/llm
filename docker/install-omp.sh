#!/bin/bash
# Install OMP from a selected GitHub release (latest when unpinned).
source /tmp/build/common.sh

OMP_ASSET="omp-linux-${NODE_ARCH}"
OMP_RELEASE="latest"
if [ -n "${OMP_VERSION:-}" ]; then
  OMP_RELEASE="tags/v${OMP_VERSION}"
fi
fetch "https://api.github.com/repos/can1357/oh-my-pi/releases/${OMP_RELEASE}" -o release.json
OMP_TAG="$(jq -er '.tag_name' release.json)"
OMP_URL="$(jq -er --arg asset "${OMP_ASSET}" '.assets[] | select(.name == $asset) | .browser_download_url' release.json)"
OMP_SHA256="$(jq -er --arg asset "${OMP_ASSET}" '.assets[] | select(.name == $asset) | .digest | sub("^sha256:"; "")' release.json)"
echo "Installing OMP ${OMP_TAG}"

fetch --speed-limit 1024 --speed-time 30 "${OMP_URL}" -o omp
echo "${OMP_SHA256}  omp" | sha256sum -c -
install -m 0755 omp /usr/local/bin/omp
