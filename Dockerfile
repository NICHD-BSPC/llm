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
ARG OMP_VERSION=
ARG REPOSITORY_URL=https://github.com/nichd-bspc/llm
ARG TARGETARCH
ARG TARGETPLATFORM

LABEL org.opencontainers.image.source="${REPOSITORY_URL}" \
      org.opencontainers.image.description="LLM agent container with Claude Code, Codex, Pi, and OMP"

# CI supplies all four exact versions. Empty values denote unpinned local builds.
LABEL io.github.nichd-bspc.llm.claude.version="${CLAUDE_VERSION}" \
      io.github.nichd-bspc.llm.codex.version="${CODEX_VERSION}" \
      io.github.nichd-bspc.llm.pi.version="${PI_VERSION}" \
      io.github.nichd-bspc.llm.omp.version="${OMP_VERSION}"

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

# Each tool is installed by its own script in docker/ and in its own layer, so
# a failure names the step that broke (the scripts run under bash with xtrace)
# and a cached local build only redoes the steps after the one that changed.
# Order is roughly least to most frequently updated.
RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=docker/common.sh,target=/tmp/build/common.sh \
    --mount=type=bind,source=docker/install-node.sh,target=/tmp/build/install-node.sh \
    bash /tmp/build/install-node.sh

RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=docker/common.sh,target=/tmp/build/common.sh \
    --mount=type=bind,source=docker/install-aws.sh,target=/tmp/build/install-aws.sh \
    --mount=type=bind,source=keys/aws-cli.asc,target=/tmp/aws-cli.asc \
    bash /tmp/build/install-aws.sh

RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=docker/common.sh,target=/tmp/build/common.sh \
    --mount=type=bind,source=docker/install-claude.sh,target=/tmp/build/install-claude.sh \
    bash /tmp/build/install-claude.sh

RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=docker/common.sh,target=/tmp/build/common.sh \
    --mount=type=bind,source=docker/install-codex.sh,target=/tmp/build/install-codex.sh \
    bash /tmp/build/install-codex.sh

RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=docker/common.sh,target=/tmp/build/common.sh \
    --mount=type=bind,source=docker/install-pi.sh,target=/tmp/build/install-pi.sh \
    bash /tmp/build/install-pi.sh

RUN --mount=type=secret,id=mitm_ca_bundle,required=false,target=/run/secrets/mitm_ca_bundle.pem,mode=0444 \
    --mount=type=bind,source=docker/common.sh,target=/tmp/build/common.sh \
    --mount=type=bind,source=docker/install-omp.sh,target=/tmp/build/install-omp.sh \
    bash /tmp/build/install-omp.sh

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
