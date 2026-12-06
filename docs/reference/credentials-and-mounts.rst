.. _credentials-and-mounts:

Credentials and mounts
======================

Mounts and AWS credential handling by :cmd:`launch.py`. For why the mounts are
so restrictive, see :ref:`container-notes-persistent-mounts`.

Default config and credential mounts
------------------------------------

By default, :cmd:`launch.py` mounts the current working directory.

Also by default, it mounts the following host paths in a tool-specific manner
into :file:`/home/devuser` inside the container when they exist:

- :cmd:`launch.py codex`: :file:`~/.codex`
- :cmd:`launch.py claude`: :file:`~/.claude` and :file:`~/.claude.json`
- :cmd:`launch.py pi`: :file:`~/.pi`
- :cmd:`launch.py omp`: :file:`~/.omp`
- :cmd:`launch.py shell`: :file:`~/.codex`, :file:`~/.claude`,
  :file:`~/.claude.json`, :file:`~/.pi`, and :file:`~/.omp`

For ``omp`` and ``shell``, the Codex access token in :file:`~/.codex/auth.json`
is additionally passed as ``OPENAI_CODEX_OAUTH_TOKEN`` (via the private
environment file, like other secrets) so OMP can use its ``openai-codex``
provider. The token is read at launch; if it is expired, it is skipped with
a warning. Run :cmd:`refresh.py --kind codex` to renew it. OMP prefers a stored
``/login`` credential over this variable.

Amazon Bedrock credential mounts are added under these circumstances:

- ``claude``: when ``CLAUDE_CODE_USE_BEDROCK=1``
- ``pi``: when ``PI_USE_BEDROCK=1``
- ``omp``: when ``OMP_USE_BEDROCK=1``
- ``shell``: when any of those three variables is ``1``

If the managed bundle under :file:`~/.aws/llm-export` is valid, ``launch.py``
automatically uses the ``llm-export`` profile unless an AWS profile or static
credentials were explicitly supplied with ``--env``. An inherited host
``AWS_PROFILE`` remains the source-profile default for :cmd:`refresh.py`, but
the valid managed bundle takes priority for the container. Only the managed
bundle is mounted in this mode, read-only. An explicit or fallback non-managed
AWS profile mounts :file:`~/.aws` read-only; static credentials do not add an
AWS mount.

Automatic selection requires more than the presence of a file: :cmd:`launch.py`
checks the managed config, exact ``credential_process`` path, process JSON
fields and expiration, and private credential-file permissions. If a managed
bundle exists but is invalid and no explicit launcher override was supplied,
launch fails early and asks you to run :cmd:`refresh.py` rather than falling
back to inherited credentials.

AWS authentication modes and precedence
---------------------------------------

Bedrock launches distinguish these credential sources, in order:

1. **Explicit static credentials.** A complete access-key and secret-key pair
   supplied with repeatable ``--env`` options takes precedence. It is delivered
   through a private temporary environment file and does not add an AWS mount.
2. **Explicit profile.** ``AWS_PROFILE`` supplied with ``--env`` selects that
   profile. The full host :file:`~/.aws` directory is mounted read-only because
   an arbitrary profile may use shared credentials, SSO cache files, or its own
   ``credential_process``.
3. **Managed profile.** With neither explicit override, a valid managed bundle
   is selected as ``llm-export`` and only :file:`~/.aws/llm-export` is mounted
   read-only. An existing invalid bundle fails with a refresh instruction
   rather than silently changing AWS identity.
4. **Inherited profile fallback.** Without a managed bundle, an inherited host
   ``AWS_PROFILE`` selects that profile and mounts :file:`~/.aws` read-only.
5. **Inherited static fallback.** If no profile or managed bundle exists, a
   complete access-key and secret-key pair inherited from the host is supported
   without an AWS mount. Partial static credentials fail validation.

When either inherited fallback is used, :cmd:`launch.py` warns that the managed
bundle is missing and suggests creating it with :cmd:`refresh.py`. Explicit
profiles and static credentials supplied with ``--env`` do not produce this
warning.

Which ``AWS_PROFILE`` to set on the local machine, a remote host, and inside
the container is described in :ref:`env-aws-profile`. To request a different
container profile, use ``launch.py --env AWS_PROFILE=...`` explicitly.

When an AWS profile is selected, :ref:`launch` deliberately removes direct
access-key, secret-key, and session-token variables so stale environment
credentials cannot shadow the profile's provider. Explicit static credentials
supplied with ``--env`` are a separate supported mode and take precedence over
profile auto-selection.

``AWS_BEARER_TOKEN_BEDROCK`` is a separate fixed bearer token, primarily for
clients that do not use the AWS SDK; see :ref:`bedrock-keys`. It is protected by
the same temporary environment-file handling when passed with ``--env``, but it
is not the managed ``llm-export`` profile.

If host proxy variables are set, :file:`launch.py` passes them through to the
container.

See :ref:`config-files` for what those files and directories contain.

Container user
--------------

The user inside the container is called ``devuser``, and the home directory is
created at :file:`/home/devuser` inside the container image.

.. _site-policy:

Site policy directories
-----------------------

Admins can enforce settings for Claude Code and Codex by putting policy files in
system directories on the host. When those directories exist on the host,
:file:`launch.py` mounts them **read-only** at the same path inside the
container, so the agent follows the same site policy it would outside the
container:

.. list-table::
   :header-rows: 1

   * - Subcommand
     - Host directory mounted
   * - ``claude``
     - :file:`/etc/claude-code` (e.g. :file:`managed-settings.json`, :file:`managed-mcp.json`)
   * - ``codex``
     - :file:`/etc/codex` (e.g. :file:`requirements.toml`, :file:`managed_config.toml`)
   * - ``shell``
     - both

If a directory doesn't exist on the host, nothing is mounted for it. The whole
directory is mounted so any admin updates will show up in running containers.

To skip these mounts, use ``--no-site-policy``. Only do this if you know
your site allows it:

.. code-block:: bash

   launch.py --no-site-policy codex

.. note::

   Only the Linux paths above are checked. On macOS, Claude Code's managed
   settings live under :file:`/Library/Application Support/ClaudeCode` and are
   not currently mounted.
