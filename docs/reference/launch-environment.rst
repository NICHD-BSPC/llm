.. _launchenv:

Container environment
=====================

This section is about environment variables that :cmd:`launch.py` sets *inside*
the container. For variables you set on the host, see
:ref:`environment-variables`.

Supply additional variables, or override any of these, with ``--env
NAME=VALUE`` (see :ref:`launch-env-option`). Values that look like secrets are
passed through a private environment file rather than as command arguments; see
:ref:`launch-sensitive-values`.

Base environment
----------------

Always set:

- ``HOME`` – set to :file:`/home/devuser`
- ``USER``, ``LOGNAME``, ``USERNAME`` – set to ``devuser``
- ``TOOL`` – the subcommand being run (``codex``, ``claude``, ``pi``, ``omp``, or ``shell``); this is only used for information
- ``HOST_MOUNT_DIR`` – the current working directory on the host
- ``PATH`` – constructed from the base Ubuntu PATH plus :file:`/home/devuser/.local/bin`, with optional prepends from ``--conda-env`` or ``--path-prepend``

Tool-specific inherited variables
---------------------------------

- For ``claude`` and ``shell``: All host environment variables starting with ``CLAUDE_CODE`` or ``ANTHROPIC_``
- For ``pi``, ``omp``, and ``shell``: All host environment variables starting with ``PI_``
- For ``omp`` and ``shell``: All host environment variables starting with ``OMP_``

OMP / shell
-----------

For ``omp`` and ``shell``:

- ``OPENAI_CODEX_OAUTH_TOKEN`` – the access token from the host's
  :file:`~/.codex/auth.json`, for OMP's ``openai-codex`` provider. Read once at
  launch; skipped (with a warning) if the file is missing or the token has
  expired. See :ref:`config-omp`.

AWS
---

When Bedrock is enabled for ``claude``, ``pi``, ``omp`` or ``shell``
by the corresponding ``*_USE_BEDROCK=1`` switch:

- Host variables starting with ``AWS_`` (for example ``AWS_REGION``) are passed
  through.
- ``AWS_PROFILE`` – ``llm-export`` when the managed bundle is selected;
  otherwise the profile given with ``--env AWS_PROFILE=...`` or inherited from
  the host.
- ``AWS_CONFIG_FILE`` – :file:`/home/devuser/.aws/llm-export/config` when the
  managed bundle is selected.
- ``AWS_ACCESS_KEY_ID``, ``AWS_SECRET_ACCESS_KEY``, ``AWS_SESSION_TOKEN`` –
  **removed** when a profile is selected, so stale keys can't shadow it; passed
  only in the static-credential modes.

Which mode applies, and what is mounted with it, is in
:ref:`aws-auth-modes`.

Proxy
-----

When set on the host:

- ``http_proxy``/``HTTP_PROXY`` and ``https_proxy``/``HTTPS_PROXY``. If only
  one case variant is set on the host, both are set in the container with that
  value.

Certificates
------------

When ``--certs`` or ``LLM_DEVCONTAINER_CERTS`` is provided
(see :ref:`enterprise-certificates`):

The file is mounted at :file:`/tmp/llm-devcontainer-cert.pem`, and each of
these is set to that path unless you set it yourself with ``--env``:

- ``SSL_CERT_FILE``
- ``GIT_SSL_CAINFO``
- ``AWS_CA_BUNDLE``
- ``REQUESTS_CA_BUNDLE``
- ``NODE_EXTRA_CA_CERTS``
- ``CURL_CA_BUNDLE``
