#!/bin/bash
# Install Claude Code from Anthropic's apt repo (method from the official docs).
source /tmp/build/common.sh

install -d -m 0755 /etc/apt/keyrings
fetch https://downloads.claude.ai/keys/claude-code.asc -o /etc/apt/keyrings/claude-code.asc
echo "deb [signed-by=/etc/apt/keyrings/claude-code.asc] https://downloads.claude.ai/claude-code/apt/stable stable main" \
  > /etc/apt/sources.list.d/claude-code.list

apt-get "${APT_OPTS[@]}" update
apt-get "${APT_OPTS[@]}" install -y --no-install-recommends "claude-code${CLAUDE_VERSION:+=${CLAUDE_VERSION}}"
apt-get clean
rm -rf /var/lib/apt/lists/*
