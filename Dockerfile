# syntax=docker/dockerfile:1.7
FROM ubuntu:24.04

ARG USERNAME=devuser
ARG USER_UID=1000
ARG USER_GID=1000
ARG DEBIAN_FRONTEND=noninteractive
ARG NODE_VERSION=26.14.0
ARG NPM_VERSION=12.2.3
ARG CLAUDE_VERSION=
ARG CODEX_VERSION=
ARG PI_VERSION=
ARG REPOSITORY_URL=https://github.com/nichd-bspc/llm
ARG TARGETARCH
ARG TARGETPLATFORM

LABEL org.opencontainers.image.source="${REPOSITORY_URL}" \
      org.opencontainers.image.description="LLM agent container with Claude Code, Codex, Pi, and OMP"

# The following --mount... construct lets us pass in temporary secrets (here,
# enterprise certs) at build time without letting them leak into the built
# container
RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    APT_HTTPS_OPTS="$(if [ -f /run/secrets/mitm_ca_bundle.pem ]; then printf '%s' '-o Acquire::https::CaInfo=/run/secrets/mitm_ca_bundle.pem'; fi)" && \
    apt-get ${APT_HTTPS_OPTS} update && \
    apt-get upgrade -y && \
    apt-get ${APT_HTTPS_OPTS} install -y --no-install-recommends \
      bash \
      bubblewrap \
      ca-certificates \
      curl \
      fzf \
      git \
      gpg \
      libatomic1 \
      jq \
      less \
      locales \
      man-db \
      procps \
      python3 \
      ripgrep \
      sudo \
      unzip \
      vim \
      xz-utils && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

RUN sed -i 's/^# *en_US.UTF-8 UTF-8$/en_US.UTF-8 UTF-8/' /etc/locale.gen && \
    locale-gen en_US.UTF-8 && \
    update-locale LANG=en_US.UTF-8 LC_ALL=en_US.UTF-8

# Add defined user with defined uid/gid
RUN groupadd -o --gid "${USER_GID}" "${USERNAME}" && \
    useradd -o --uid "${USER_UID}" --gid "${USER_GID}" --create-home --shell /bin/bash "${USERNAME}" && \
    mkdir -p /etc/sudoers.d && \
    echo "${USERNAME} ALL=(ALL) NOPASSWD:ALL" > "/etc/sudoers.d/${USERNAME}" && \
    chmod 0440 "/etc/sudoers.d/${USERNAME}"

# Detect architecture once and store mappings for later RUN commands
RUN case "${TARGETARCH}" in \
    amd64) \
      echo 'AWS_ARCH=x86_64' >> /etc/arch.env && \
      echo 'CLAUDE_PLATFORM=linux-x64' >> /etc/arch.env && \
      echo 'CODEX_ASSET=codex-x86_64-unknown-linux-musl.tar.gz' >> /etc/arch.env && \
      echo 'CODEX_BINARY=codex-x86_64-unknown-linux-musl' >> /etc/arch.env && \
      echo 'NODE_ARCH=x64' >> /etc/arch.env ;; \
    arm64) \
      echo 'AWS_ARCH=aarch64' >> /etc/arch.env && \
      echo 'CLAUDE_PLATFORM=linux-arm64' >> /etc/arch.env && \
      echo 'CODEX_ASSET=codex-aarch64-unknown-linux-musl.tar.gz' >> /etc/arch.env && \
      echo 'CODEX_BINARY=codex-aarch64-unknown-linux-musl' >> /etc/arch.env && \
      echo 'NODE_ARCH=arm64' >> /etc/arch.env ;; \
    *) echo "Unsupported architecture: ${TARGETPLATFORM}/${TARGETARCH}" >&2; exit 1 ;; \
  esac

# Various env vars
ENV DEVCONTAINER=true \
    HOME=/home/${USERNAME} \
    SHELL=/bin/bash \
    EDITOR=vim \
    VISUAL=vim \
    LANG=en_US.UTF-8 \
    LC_ALL=en_US.UTF-8 \
    LANGUAGE=en_US:en \
    TERM=xterm-256color \
    COLORTERM=truecolor \
    # Claude Code complains if this is not in the PATH \
    PATH="$PATH:/home/${USERNAME}/.local/bin"

RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=keys/aws-cli.asc,target=/tmp/aws-cli.asc \
  APT_HTTPS_OPTS="$(if [ -f /run/secrets/mitm_ca_bundle.pem ]; then printf '%s' '-o Acquire::https::CaInfo=/run/secrets/mitm_ca_bundle.pem'; fi)" && \
  export CURL_CA_BUNDLE="${CURL_CA_BUNDLE:-/etc/ssl/certs/ca-certificates.crt}" && \
  if [ -f /run/secrets/mitm_ca_bundle.pem ]; then CURL_CA_BUNDLE=/run/secrets/mitm_ca_bundle.pem; fi && \
  export CURL_CA_BUNDLE && \
  . /etc/arch.env && \
  \
  # Install Node.js from the official upstream tarball. \
  NODE_DISTRO="node-v${NODE_VERSION}-linux-${NODE_ARCH}" && \
  NODE_TARBALL="${NODE_DISTRO}.tar.xz" && \
  curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/SHASUMS256.txt" -o /tmp/SHASUMS256.txt && \
  curl -fsSL "https://nodejs.org/dist/v${NODE_VERSION}/${NODE_TARBALL}" -o /tmp/node.tar.xz && \
  EXPECTED_SHA256="$(awk -v tarball="${NODE_TARBALL}" '$2 == tarball { print $1 }' /tmp/SHASUMS256.txt)" && \
  test -n "${EXPECTED_SHA256}" && \
  echo "${EXPECTED_SHA256}  /tmp/node.tar.xz" | sha256sum -c - && \
  tar -xJf /tmp/node.tar.xz -C /usr/local --strip-components=1 --no-same-owner && \
  rm -f /tmp/SHASUMS256.txt /tmp/node.tar.xz && \
  \
  # Update npm to pinned version. \
  # --ignore-scripts: npm's install-time lifecycle scripts run as root here, \
  # and none of the packages we install need them (as of this writing the \
  # only one in the tree is protobufjs's postinstall, which only prints a \
  # version-scheme warning). Re-check if a harness stops working after an \
  # update. \
  npm install -g --ignore-scripts npm@${NPM_VERSION} && \
  \
  # Install AWS CLI v2, verifying AWS's PGP signature over the zip. \
  # keys/aws-cli.asc is the "AWS CLI Team" key from the AWS CLI install docs \
  # (fingerprint pinned below), dearmored for gpgv's binary keyring format. \
  # --status-fd output is checked for VALIDSIG with the exact fingerprint so a \
  # signature from any other key in the keyring can't pass. \
  AWS_CLI_KEY_FPR=FB5DB77FD5C118B80511ADA8A6310ACC4672475C && \
  gpg --batch --yes --dearmor --output /tmp/aws-cli.gpg /tmp/aws-cli.asc && \
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-${AWS_ARCH}.zip" -o /tmp/awscliv2.zip && \
  curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-${AWS_ARCH}.zip.sig" -o /tmp/awscliv2.zip.sig && \
  gpgv --keyring /tmp/aws-cli.gpg --status-fd 1 /tmp/awscliv2.zip.sig /tmp/awscliv2.zip \
    | grep -q "^\[GNUPG:\] VALIDSIG ${AWS_CLI_KEY_FPR} " && \
  cd /tmp && unzip -q awscliv2.zip && \
  ./aws/install --bin-dir /usr/local/bin --install-dir /usr/local/aws-cli --update && \
  rm -rf /tmp/aws /tmp/awscliv2.zip /tmp/awscliv2.zip.sig /tmp/aws-cli.gpg && \
  \
  # Claude Code installation method from official docs \
  install -d -m 0755 /etc/apt/keyrings && \
  curl -fsSL https://downloads.claude.ai/keys/claude-code.asc \
    -o /etc/apt/keyrings/claude-code.asc && \
  echo "deb [signed-by=/etc/apt/keyrings/claude-code.asc] https://downloads.claude.ai/claude-code/apt/stable stable main" \
    | tee /etc/apt/sources.list.d/claude-code.list && \
  apt-get ${APT_HTTPS_OPTS} update && apt-get ${APT_HTTPS_OPTS} install -y --no-install-recommends claude-code && \
  \
  # Codex installation from official docs \
  npm i -g --ignore-scripts @openai/codex && \
  \
  # This finds the codex npm package and puts it in a stable location that we \
  # can use in launch.py to handle the codex daemon, making sure it's running \
  # the same version as the version of Codex we just installed.
  CODEX_PACKAGE="$(find /usr/local/lib/node_modules/@openai/codex -name codex-package.json -print -quit)" && \
  test -n "${CODEX_PACKAGE}" && \
  ln -s "$(dirname "${CODEX_PACKAGE}")" /opt/codex-daemon && \
  \
  # Pi installation from official docs \
  npm install -g --ignore-scripts @earendil-works/pi-coding-agent && \
  \
  # OMP installation from the latest GitHub release \
  OMP_ASSET="omp-linux-${NODE_ARCH}" && \
  OMP_RELEASE="$(curl -fsSL --connect-timeout 10 --max-time 60 https://api.github.com/repos/can1357/oh-my-pi/releases/latest)" && \
  OMP_URL="$(printf '%s' "${OMP_RELEASE}" | jq -er --arg asset "${OMP_ASSET}" '.assets[] | select(.name == $asset) | .browser_download_url')" && \
  OMP_SHA256="$(printf '%s' "${OMP_RELEASE}" | jq -er --arg asset "${OMP_ASSET}" '.assets[] | select(.name == $asset) | .digest | sub("^sha256:"; "")')" && \
  curl -fsSL --connect-timeout 10 --speed-limit 1024 --speed-time 30 "${OMP_URL}" -o /tmp/omp && \
  echo "${OMP_SHA256}  /tmp/omp" | sha256sum -c - && \
  install -m 0755 /tmp/omp /usr/local/bin/omp && \
  rm -f /tmp/omp && \
  \
  # Clean up npm cache
  rm -rf /root/.npm /home/${USERNAME}/.npm

RUN mkdir -p \
      /workspace \
      /home/${USERNAME} && \
    chown -R ${USER_UID}:${USER_GID} \
      /workspace \
      /home/${USERNAME} && \
    # Mount points for host site policy dirs (see POLICY_PATHS in launch.py). \
    # Singularity can't create bind targets in a read-only SIF. \
    mkdir -p /etc/claude-code /etc/codex

# Models often reach for python, but on ubuntu 24.04 only python3 is available. So symlink it.
RUN ln -s /usr/bin/python3 /usr/bin/python

USER ${USERNAME}
WORKDIR /workspace
CMD ["/bin/bash"]
