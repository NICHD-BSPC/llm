#!/bin/bash
# Install Node.js from the official upstream tarball, then the pinned npm.
source /tmp/build/common.sh

NODE_TARBALL="node-v${NODE_VERSION}-linux-${NODE_ARCH}.tar.xz"
fetch "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt" -o SHASUMS256.txt
fetch "https://nodejs.org/dist/v${NODE_VERSION}/${NODE_TARBALL}" -o "${NODE_TARBALL}"
grep " ${NODE_TARBALL}\$" SHASUMS256.txt | sha256sum -c -
tar -xJf "${NODE_TARBALL}" -C /usr/local --strip-components=1 --no-same-owner

# C headers are only used to compile native addons. There's no compiler in the
# image, and node-gyp downloads matching headers on demand anyway so they
# should be fine to remove..
rm -rf /usr/local/include/node

npm install -g --ignore-scripts "npm@${NPM_VERSION}"

# Clean up caches
rm -rf /root/.npm "${HOME}/.npm"
