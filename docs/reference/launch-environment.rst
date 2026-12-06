.. _launchenv:

Environment variables created by :file:`launch.py`
==================================================

Supply additional env vars at the command line with ``--env NAME=VALUE``. This
can be used to override defaults. The following environment variables are set by
default in the container:

**Base environment:**

- ``HOME`` – set to ``/home/devuser``
- ``USER``, ``LOGNAME``, ``USERNAME`` – set to ``devuser``
- ``TOOL`` – the subcommand being run (``codex``, ``claude``, ``pi``, ``omp``, or ``shell``); this is only used for information
- ``HOST_MOUNT_DIR`` – the current working directory on the host
- ``PATH`` – constructed from the base Ubuntu PATH plus ``/home/devuser/.local/bin``, with optional prepends from ``--conda-env`` or ``--path-prepend``

**Tool-specific inherited variables:**

- For ``claude`` and ``shell``: All host environment variables starting with ``CLAUDE_CODE`` or ``ANTHROPIC_``
- For ``pi``, ``omp``, and ``shell``: All host environment variables starting with ``PI_``
- For ``omp`` and ``shell``: All host environment variables starting with ``OMP_``
- For ``claude``, ``pi``, ``omp``, and ``shell``: When Bedrock is enabled via
  the corresponding launcher switch: Host environment variables starting with
  ``AWS_``. If ``AWS_PROFILE`` is set or the automatic ``llm-export`` profile
  is in use, direct static credential variables are not sent to the container
  so that the selected profile's ``credential_process`` works properly.
  Sensitive AWS values that are sent use a private temporary environment file
  and do not appear in container-runtime command arguments.

**Certificate variables (when** ``--certs`` **is provided):**

When ``--certs`` (or ``LLM_DEVCONTAINER_CERTS``) is provided (see
:ref:`enterprise-certificates`), that file is mounted into the container at
:file:`/tmp/llm-devcontainer-cert.pem` and the following env vars are set,
pointing to that path:

- ``SSL_CERT_FILE``
- ``GIT_SSL_CAINFO``
- ``AWS_CA_BUNDLE``
- ``REQUESTS_CA_BUNDLE``
- ``NODE_EXTRA_CA_CERTS``
- ``CURL_CA_BUNDLE``
