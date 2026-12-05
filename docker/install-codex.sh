#!/bin/bash
# Install Codex from npm (method from the official docs).
source /tmp/build/common.sh

npm install -g --ignore-scripts "@openai/codex@${CODEX_VERSION:-latest}"

# Put the codex native package in a stable location that launch.py uses to run
# the codex daemon, so the daemon matches the version of Codex just installed.
CODEX_PACKAGE="$(find /usr/local/lib/node_modules/@openai/codex -name codex-package.json -print -quit)"
if [ -z "${CODEX_PACKAGE}" ]; then
  echo "codex-package.json not found; has the @openai/codex package layout changed?" >&2
  exit 1
fi
ln -s "$(dirname "${CODEX_PACKAGE}")" /opt/codex-daemon

rm -rf /root/.npm "${HOME}/.npm"
