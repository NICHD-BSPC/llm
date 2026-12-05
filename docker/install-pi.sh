#!/bin/bash
# Install Pi from npm (method from the official docs).
source /tmp/build/common.sh

npm install -g --ignore-scripts "@earendil-works/pi-coding-agent@${PI_VERSION:-latest}"

rm -rf /root/.npm "${HOME}/.npm"
