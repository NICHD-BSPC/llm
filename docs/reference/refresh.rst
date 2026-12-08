.. _refresh:

:cmd:`refresh.py`
=================

Refreshes credentials locally, and optionally copies them to a remote host.

- Refreshes Codex authentication (:file:`~/.codex/auth.json`). This is mounted
  inside running Codex containers, so they will see the new credentials when
  refreshed.
- Refreshes AWS SSO credentials and exports a managed profile bundle under
  :file:`~/.aws/llm-export`. The bundle is used via ``credential_process`` so
  containers can read refreshed credentials; see :ref:`config-aws-export` for
  why this indirection exists.
- Converts the OpenAI auth tokens in :file:`~/.codex/auth.json` to
  a Pi-compatible format and stores in :file:`~/.pi/agent/auth.json` so that Pi
  can use ChatGPT Enterprise within a container. This needs the
  :ref:`auth-reload <pi-auth-reload>` extension installed in order to have
  credentials refreshed mid-session (otherwise you'd need to quit and resume
  the session).
- Optionally pushes refreshed credentials to a remote host (such as an HPC cluster).
- Optionally pushes entire config directories to remote.
- Optionally prints Bedrock bearer-token exports for tools that do not use the AWS SDK.

.. sphinx_argparse_cli::
   :module: refresh
   :func: build_parser
   :prog: refresh.py
   :title: Options
   :no_default_values:

.. _refresh-kind:

What ``--kind`` covers
----------------------

``--kind`` selects credentials and, with ``--full``, agent configuration.
OMP reuses the AWS export for Bedrock and the Codex token for ChatGPT
Enterprise. ``claude`` is really "the AWS/Bedrock export"; it is not specific
to Claude Code.

.. list-table::
   :header-rows: 1
   :widths: 10 26 32 32

   * - Kind
     - Refreshed locally
     - Pushed with ``--remote`` (and with ``--full``)
     - Needed by
   * - ``claude``
     - AWS SSO login if needed; managed bundle :file:`~/.aws/llm-export`
     - :file:`~/.aws/llm-export` (``--full`` adds
       :file:`~/.claude/settings.json`, :file:`~/.claude.json`,
       :file:`~/.claude/skills`)
     - Claude Code, Pi on Bedrock, OMP on Bedrock
   * - ``codex``
     - :file:`~/.codex/auth.json` (:cmd:`codex login` if needed), converted
       to :file:`~/.pi/agent/auth.json`
     - :file:`~/.codex/auth.json` (``--full`` adds :file:`~/.codex/config.toml`,
       :file:`~/.codex/skills`, :file:`~/.codex/memories`)
     - Codex; OMP with ChatGPT Enterprise (``OPENAI_CODEX_OAUTH_TOKEN``)
   * - ``pi``
     - Both of the above
     - :file:`~/.pi/agent/auth.json`, :file:`~/.aws/llm-export` (``--full``
       adds :file:`~/.pi/agent/settings.json`, :file:`~/.pi/agent/skills`,
       :file:`~/.pi/agent/extensions`)
     - Pi (Bedrock or ChatGPT Enterprise)
   * - ``omp``
     - Both AWS and Codex credentials (also converts Codex auth for Pi)
     - :file:`~/.codex/auth.json`, :file:`~/.aws/llm-export` (``--full``
       adds :file:`~/.omp/agent/config.yml`, :file:`~/.omp/agent/skills`,
       :file:`~/.omp/agent/extensions`)
     - OMP (Bedrock or ChatGPT Enterprise)
   * - ``all`` (default)
     - Both of the above
     - The union of the four rows
     - Everything

Sessions, caches, and other credientials are not copied, even with ``--full``.
:cmd:`refresh.py --show-files` prints the exact lists.

Notes on options
----------------

``--remote HOST`` pushes with :cmd:`rsync` over SSH, as ``--user`` (default:
your local username). Only the paths in the table are copied; the local
:file:`~/.aws/sso` cache never is. If the push fails (for example, the host is
unreachable), the local refresh still stands and :cmd:`refresh.py` exits with
status 75.

``--full`` adds the config paths in the table to the push. It has no effect
without ``--remote``.

``--no-export-creds`` skips writing :file:`~/.aws/llm-export` and skips pushing
it to the remote, even if a stale bundle already exists locally. It does not
delete an older bundle already present on the remote. AWS SSO login still
happens for kinds that need it.

``--bedrock-export`` is a separate execution mode. It ignores ``--kind`` and
``--remote`` and does not enter the normal credential-refresh or transfer
workflow. It prints a shell command; wrap it in :cmd:`eval "$(...)"`.

``--notification-events`` prints machine-readable event lines on stderr; it is
used by :file:`refresh_macos_shortcut.sh`.

.. _refresh-aws-profile:

Selecting the AWS source profile
--------------------------------

:cmd:`refresh.py` reads credentials from a *source* profile and writes them to
the managed ``llm-export`` *destination* profile. The source profile is
resolved once per run, in this order:

1. ``--aws-profile PROFILE``
2. an inherited ``AWS_PROFILE`` environment variable
3. otherwise, normal AWS CLI default-profile behavior

The resolved profile is used consistently for the credential expiration check,
:cmd:`aws sso login`, the process-format credential export, and Bedrock
bearer-token generation. The selected source profile name and the destination
profile name are logged; credential values never are.

There is no separate profile configuration file for this tool -- use the AWS
CLI's own profiles.

.. seealso::

   :ref:`refresh-credentials` for task-oriented examples, and
   :ref:`refresh-macos-shortcut` to run it from a Shortcut.
