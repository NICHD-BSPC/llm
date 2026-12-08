.. _credentials-and-mounts:

Credentials and mounts
======================

Mounts and AWS credential handling by :cmd:`launch.py`. For why the mounts are
so restrictive, see :ref:`container-notes-persistent-mounts`; for what this
does *not* protect, see :ref:`isolation-limits`.

Default config and credential mounts
------------------------------------

By default, :cmd:`launch.py` mounts the current working directory
**read-write** at the same path (``--global-read-only``, ``--ro``, ``--mask``
and ``--workspace-mount`` change this; see :ref:`mount-and-protect-files`).

It also mounts the following host paths, when they exist, into
:file:`/home/devuser` inside the container:

.. list-table::
   :header-rows: 1
   :widths: 22 48 30

   * - Subcommand
     - Host paths
     - Access
   * - ``codex``
     - :file:`~/.codex`
     - read-write
   * - ``claude``
     - :file:`~/.claude`, :file:`~/.claude.json`
     - read-write
   * - ``pi``
     - :file:`~/.pi`
     - read-write
   * - ``omp``
     - :file:`~/.omp`
     - read-write
   * - ``shell``
     - all of the above
     - read-write
   * - any, with Bedrock enabled
     - :file:`~/.aws/llm-export` or :file:`~/.aws`, depending on the mode
       (:ref:`below <aws-auth-modes>`)
     - read-only
   * - ``claude``, ``codex``, ``shell``
     - site policy directories (:ref:`below <site-policy>`)
     - read-only
   * - any, with ``--certs``
     - the PEM bundle, at :file:`/tmp/llm-devcontainer-cert.pem`
     - read-only

The agent config directories are read-write so that sessions, settings and
logins persist. That also means the agent can change its own host
configuration; see :ref:`isolation-limits`.

For ``codex`` and ``shell``, parts of :file:`~/.codex` used by the Codex daemon
are overlaid with per-container temporary directories; see
:ref:`isolation-codex-daemon`.

For ``omp`` and ``shell``, the Codex access token in :file:`~/.codex/auth.json`
is additionally passed as ``OPENAI_CODEX_OAUTH_TOKEN`` (via the private
environment file, like other secrets) so OMP can use its ``openai-codex``
provider. The token is read at launch; if it is expired, it is skipped with
a warning. Run :cmd:`refresh.py --kind codex` to renew it. OMP prefers a stored
``/login`` credential over this variable.

See :ref:`config-files` for what those files and directories contain, and
:ref:`launchenv` for the variables set alongside them.

.. _aws-auth-modes:

AWS authentication modes and precedence
---------------------------------------

AWS handling is enabled per subcommand:

- ``claude``: when ``CLAUDE_CODE_USE_BEDROCK=1``
- ``pi``: when ``PI_USE_BEDROCK=1``
- ``omp``: when ``OMP_USE_BEDROCK=1``
- ``shell``: when any of those three variables is ``1``

:cmd:`launch.py` then uses the first of these modes that applies:

.. list-table::
   :header-rows: 1
   :widths: 4 20 30 22 24

   * - #
     - Mode
     - Trigger
     - Mounted (read-only)
     - Environment
   * - 1
     - Explicit static credentials
     - ``--env AWS_ACCESS_KEY_ID=... --env AWS_SECRET_ACCESS_KEY=...``
     - nothing
     - keys via the private env file; ``AWS_PROFILE`` removed
   * - 2
     - Explicit profile
     - ``--env AWS_PROFILE=...``
     - :file:`~/.aws` (or only :file:`~/.aws/llm-export` if the profile is
       ``llm-export``)
     - that ``AWS_PROFILE``; static keys removed
   * - 3
     - Managed profile
     - :file:`~/.aws/llm-export` exists and no explicit override
     - :file:`~/.aws/llm-export` only
     - ``AWS_PROFILE=llm-export``, ``AWS_CONFIG_FILE``; static keys removed
   * - 4
     - Inherited profile fallback
     - no managed bundle; host ``AWS_PROFILE`` set
     - :file:`~/.aws`
     - host ``AWS_PROFILE``; static keys removed
   * - 5
     - Inherited static fallback
     - no managed bundle or profile; complete key pair in the host environment
     - nothing
     - host keys via the private env file

Notes:

- Mode 2 mounts all of :file:`~/.aws` because an arbitrary profile may use
  shared credentials, SSO cache files, or its own ``credential_process``.
- Mode 3 requires more than the presence of a file: :cmd:`launch.py` checks the
  managed config, exact ``credential_process`` path, process JSON fields and
  expiration, and private credential-file permissions. If the bundle exists but
  is invalid, launch fails and asks you to run :cmd:`refresh.py`, rather than
  silently falling back to a different AWS identity.
- A valid managed bundle takes priority over an inherited host
  ``AWS_PROFILE``. The host ``AWS_PROFILE`` is still the source-profile default
  for :cmd:`refresh.py`.
- Modes 4 and 5 print a warning that the managed bundle is missing and suggest
  creating it with :cmd:`refresh.py`. Partial static credentials fail
  validation.
- Static keys are removed whenever a profile is selected so stale environment
  credentials cannot shadow the profile's provider.

Which ``AWS_PROFILE`` to set on the local machine, a remote host, and inside
the container is described in :ref:`env-aws-profile`.

``AWS_BEARER_TOKEN_BEDROCK`` is a separate fixed bearer token, primarily for
clients that do not use the AWS SDK; see :ref:`bedrock-keys`. It is protected by
the same temporary environment-file handling when passed with ``--env``, but it
is not the managed ``llm-export`` profile.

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
