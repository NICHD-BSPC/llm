.. _config-files:

Configuration files
===================

The configuration and credential files used by the agent tools in this
repository, and which of them :ref:`launch` mounts into containers. For
how-to guidance, see :ref:`config-codex`, :ref:`config-claude`,
:ref:`config-pi` and :ref:`config-omp`.

.. _ref-config-codex:

Codex
-----

- :file:`~/.codex`: Config, skills, persistent state directory. **Mounted read-write into containers running Codex.**
- :file:`~/.codex/config.toml`: Config file
- :file:`~/.codex/auth.json`: Credentials

.. _ref-config-claude:

Claude Code
-----------

Both of these paths are **mounted read-write into containers running Claude.**

- :file:`~/.claude/`: Config, skills, persistent state directory.
  On Linux, including in the containers, this is also where the Claude account
  login is stored (:file:`~/.claude/.credentials.json`). On macOS the login is
  in the Keychain instead; see :ref:`claude-login`.
- :file:`~/.claude.json` – UI settings, metrics, and approved directories

:file:`~/.claude.json` needs to at least exist and contain an empty JSON
object (``{}``); otherwise Claude Code can hang at startup. :ref:`launch`
creates it (and :file:`~/.claude/`) automatically if missing.

.. _ref-config-aws:

AWS
---

- :file:`~/.aws`: User-managed AWS config directory. It is mounted read-only
  only when a non-managed profile is selected (explicitly or as a fallback);
  see :ref:`aws-auth-modes`.
- :file:`~/.aws/config`: contains user-managed profile information such as SSO
  sessions and account IDs.
- :file:`~/.aws/sso`: SSO token cache, written by :cmd:`aws sso login`. It is
  used locally to refresh role credentials and is not copied to remote systems.
- :file:`~/.aws/llm-export`: managed bundle written by :ref:`refresh`. It
  contains the ``llm-export`` config and short-lived process-provider JSON and
  is mounted read-only when that managed profile is selected. Its
  :file:`config` is script-owned and is replaced in full on each export; the
  user-managed :file:`~/.aws/config` is not changed.

See :ref:`credentials-and-mounts` for which of these are mounted in each mode, and
:ref:`aws-credential-flow` for how the ``llm-export`` bundle works.

.. _ref-config-pi:

Pi
--

- :file:`~/.pi`: Config, skills, extensions, persistent state directory.
  **Mounted read-write into containers running Pi.**
- :file:`~/.pi/agent/auth.json`: ChatGPT Enterprise credentials in Pi's
  format. :ref:`refresh` converts it from :file:`~/.codex/auth.json`. Pi reads
  it only at startup, unless you install the
  :ref:`auth-reload <pi-auth-reload>` extension.
- :file:`~/.pi/agent/extensions`: Pi extensions, such as
  :file:`tools/reload-auth.ts` from this repo.

.. _ref-config-omp:

OMP
---

- :file:`~/.omp`: OMP settings, sessions, caches, and stored credentials.
  **Mounted read-write** into containers started with :cmd:`launch.py omp` or
  :cmd:`launch.py shell`, so settings changed inside the container persist on
  the host.
- :file:`~/.omp/agent/config.yml`: global settings.
- :file:`.omp/config.yml` (in the working directory): project settings.
