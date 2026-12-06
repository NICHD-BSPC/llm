.. _troubleshooting:

Troubleshooting
===============

This page collects common issues and how to diagnose them. When something
goes wrong, start with :ref:`ts-general-checks` and then look for a section
matching your symptoms.

.. _ts-general-checks:

General checks
--------------

**Are the scripts on your PATH?**

:file:`launch.py` must be available on every machine where you run containers
(local and remote). :file:`refresh.py` is only needed on the local machine.

.. code-block:: bash

   which launch.py    # should print a path
   which refresh.py   # local machine only

If either command prints nothing, add the directory containing the scripts to
your ``PATH`` (see :ref:`getscripts`), or call the script by its full path.

On a remote system it is easy to forget to download :file:`launch.py` or to
put it somewhere that is not on the ``PATH``.

**Are required environment variables set?**

Many problems come down to missing or incorrect environment variables. Check
the critical ones (on **each** system you are running containers on):

.. code-block:: bash

   # For Claude Code / Pi with Bedrock
   echo $CLAUDE_CODE_USE_BEDROCK   # should be 1 for Claude
   echo $AWS_PROFILE               # locally, should be your account profile. Remote, should be empty
   echo $AWS_REGION                # should be your region, e.g. us-east-1

   # For Pi with Bedrock
   echo $PI_USE_BEDROCK            # should be 1

   # For OMP with Bedrock
   echo $OMP_USE_BEDROCK           # should be 1

If any of these are blank, add them to your :file:`~/.bashrc` (or equivalent)
and source it or open a new terminal.

**Do the credential files exist?**

.. code-block:: bash

   # Codex
   ls ~/.codex/auth.json

   # Claude / Pi managed AWS export
   ls ~/.aws/llm-export/config
   ls ~/.aws/llm-export/credentials.json

   # Claude Code config
   ls ~/.claude.json
   ls -d ~/.claude

If :file:`~/.codex/auth.json` or the :file:`~/.aws/llm-export` files are
missing, run :ref:`refresh` to create them. :file:`~/.claude.json` and
:file:`~/.claude` are created by :ref:`launch` the first time you run
:cmd:`launch.py claude`.

.. _ts-container-runtime:

Container runtime not found
---------------------------

**Symptom:** ``missing command 'podman' in PATH`` or ``missing command
'singularity' in PATH``.

**Podman (Mac):**

- Install `Podman Desktop <https://podman-desktop.io/>`__ and make sure it is
  running. The Podman CLI requires the Podman machine to be started.
- Verify: :cmd:`podman --version`

**Singularity (Linux / HPC):**

- Singularity is typically provided as a module on HPC systems. On
  :nih:`NIH-specific` Biowulf:

  .. code-block:: bash

     module load singularity
     singularity --version

- This must be done *after* getting an interactive node (e.g., :cmd:`sinteractive`).
  Singularity may not be available on login nodes.

.. _ts-image-not-found:

Container image not found
-------------------------

**Symptom:** ``podman image '...' not found`` or ``singularity image '...'
not found``.

**Podman:**

The default image is pulled automatically on first use. If you specified
a custom ``--image-name``, make sure you have either built it locally with
:ref:`build` or that it is available on the registry.

The default harness aliases refresh when a new version is released or their
images reach the staleness threshold (if the builds succeed; see
:ref:`images-created`). :cmd:`launch.py` runs ``podman run --pull=newer``,
so Podman pulls a changed image automatically. To force a pull,
use ``launch.py --backend podman --pull codex``. Version tags such as
``codex-0.125.0`` also move in these periodic refreshes. To keep the image contents
unchanged, use a digest (for example ``--image-name
ghcr.io/nichd-bspc/llm@sha256:…``).

You can also pull the tag for the harness you are launching
(``codex-latest``, ``claude-latest``, ``pi-latest``, or ``omp-latest``), or
``latest`` if you use :cmd:`launch.py --tag latest` or :cmd:`launch.py shell`:

.. code-block:: bash

   podman pull ghcr.io/nichd-bspc/llm:codex-latest

**Singularity:**

The default SIF is pulled automatically from GitHub Container Registry. If you
specified a custom ``--sif-path``, make sure the file exists:

.. code-block:: bash

   ls -lh /path/to/your.sif

- If using ``oras://`` URIs on a system that requires authentication to
  the registry, check that you can reach it.

.. _ts-credentials-expired:

Credentials expired or missing
------------------------------

**Symptom:** The agent starts but cannot connect to the model, or you see
authentication errors like ``ExpiredTokenException``, ``UnauthorizedException``,
or ``The SSO session ... has expired``.

1. On your **local** machine, run :ref:`refresh`:

   .. code-block:: bash

      refresh.py

2. If the session is on a **remote** system, include the hostname:

   .. code-block:: bash

      refresh.py --remote biowulf.nih.gov

3. You do **not** normally need to recreate the container. Updates are visible
   through the managed directory mount. SDKs may cache credentials until their
   normal refresh point, so this does not guarantee that every already-running
   agent uses the new value immediately.

4. Re-send your last prompt after refreshing.

5. If the agent continues to use expired credentials, stop and restart only the
   agent process inside the container. In an interactive shell this means exit
   and start the agent again; if the agent is the container's main process,
   exit and rerun :cmd:`launch.py`.

**Check managed credential permissions without displaying secrets:**

.. code-block:: bash

   # macOS / BSD stat
   stat -f '%Sp %N' ~/.aws ~/.aws/llm-export ~/.aws/llm-export/credentials.json

   # Linux / GNU stat
   stat -c '%A %a %n' ~/.aws ~/.aws/llm-export ~/.aws/llm-export/credentials.json

The credential JSON must not be group- or world-readable (normally mode
``0600``). A bundle created by :cmd:`refresh.py` normally has mode ``0700``.
An existing user-managed :file:`~/.aws` directory keeps its existing mode.
Never use :cmd:`cat` or verbose shell tracing to troubleshoot the credential
JSON since this leaks the secrets.

**Codex login failures:**

:cmd:`refresh.py` calls :cmd:`codex login` under the hood. If this fails,
verify that Codex is installed locally:

.. code-block:: bash

   which codex
   codex --version

If Codex is not installed, follow the local install steps in
:doc:`/getting-started-codex`.

**AWS SSO login failures:**

:cmd:`refresh.py` calls :cmd:`aws sso login` under the hood. If this
fails:

- Verify AWS CLI v2 is installed: :cmd:`aws --version` (must be ``2.x``)
- Verify your profile is configured: :cmd:`aws configure list`
- Verify ``AWS_PROFILE`` is set correctly
- Try logging in manually: :cmd:`aws sso login`
- See :ref:`set-up-aws-sso` for the full SSO setup walkthrough

.. _ts-ssl-tls:

SSL/TLS connection errors
-------------------------

**Symptom:** Connection errors inside the container, especially on VPN or
enterprise networks. You may see messages about certificate verification
failures, ``CERTIFICATE_VERIFY_FAILED``, or ``SSL: CERTIFICATE_VERIFY_FAILED``.

For example:

.. code-block:: text

   ⚠ MCP client for `codex_apps` failed to start: MCP startup failed: handshaking with MCP server failed: Send message error Transport [rmcp::transport::worker::WorkerTransport<rmcp::transport::streamable_http_client
   ::StreamableHttpClientWorker<codex_rmcp_client::http_client_adapter::StreamableHttpClientAdapter>>] error: Client error: HTTP request failed: http/request failed: error sending request for url
   (https://chatgpt.com/backend-api/wham/apps), when send initialize request

   ⚠ MCP startup incomplete (failed: codex_apps)

The issue is that the container does not have access to host-installed
enterprise certificates. See :ref:`enterprise-certificates` for full details.

If you are **not** on VPN or an enterprise network and still see SSL errors,
make sure you are not accidentally setting ``LLM_DEVCONTAINER_CERTS``. In some
cases, being on an enterprise network is fine (and doesn't need ``--certs``)
but a VPN connection to the same network *does* need ``--certs``.


.. _ts-remote:

Remote system issues
--------------------

Credentials must be refreshed on the local machine and pushed to the remote;
see :ref:`container-notes-login-model` for why this is necessary.

**Credentials not arriving on remote:**

:cmd:`refresh.py --remote HOST` uses :cmd:`rsync` over SSH. If credentials
do not appear on the remote:

- Verify you can SSH to the host without errors: :cmd:`ssh HOST hostname`
- Check that :cmd:`rsync` is available locally: :cmd:`which rsync`
- Use ``--show-files`` to see what would be transferred:

  .. code-block:: bash

     refresh.py --show-files

- Run with ``--full`` if you need to push entire config directories (not
  just credentials):

  .. code-block:: bash

     refresh.py --full --remote biowulf.nih.gov

**Environment variables not set on remote:**

Environment variables exported in your *local* :file:`~/.bashrc` are not
available on the remote host. You must also add the relevant exports
(``CLAUDE_CODE_USE_BEDROCK``, ``AWS_REGION``, model defaults, etc.) to the
**remote** :file:`~/.bashrc`.

When the managed bundle under :file:`~/.aws/llm-export` is valid on the remote,
:file:`launch.py` will automatically use the ``llm-export`` AWS profile, so
explicitly setting ``AWS_PROFILE`` on the remote is optional (see
:ref:`env-aws-profile`).

If you use :cmd:`sinteractive` on Biowulf, note that the interactive node
inherits the login node's environment, so exporting in :file:`~/.bashrc` on
Biowulf is sufficient.

.. _ts-singularity:

Singularity-specific issues
---------------------------

**Home directory warnings:**

Singularity normally auto-mounts your home directory. :cmd:`launch.py`
disables this for isolation (see :ref:`container-notes-persistent-mounts`).
If you see warnings about home directory handling, they can generally be
ignored.

**File permission errors:**

Singularity maps your host UID into the container. If files inside the
container are owned by a different user, you may get permission errors. This
usually happens when using a custom SIF built with different user
assumptions. The default image uses ``devuser`` (UID 1000), and
:cmd:`launch.py` handles the mapping.

**Module not loaded:**

On HPC systems, remember to load the Singularity module before running
:cmd:`launch.py`:

.. code-block:: bash

   module load singularity

**Host directories are missing inside the container:**

If you see a warning like::

   WARNING: Ignoring host bind variables SINGULARITY_BINDPATH; their mounts will not be applied.

it means :cmd:`launch.py` removed bind variables from your environment on
purpose (see :ref:`singularity-isolation`) to avoid implicitly mounting paths
inside the container. Site modules sometimes set these variables. However
admin-configured paths (``bind path`` in :file:`singularity.conf` or
:file:`apptainer.conf`) remain enabled by default. Options:

- Mount just the paths you need: ``launch.py --mount /data/project codex``, or
  set them in ``LLM_DEVCONTAINER_MOUNTS``.
- Keep your bind variables: ``launch.py --allow-host-binds codex``.

Use ``--dry-run`` to see exactly which variables are removed (shown as
``env -u ...``) and the final ``--no-mount`` value.

**"mount point does not exist" for /etc/claude-code or /etc/codex:**

Site policy directories are mounted at the same path in the container (see
:ref:`site-policy`). Singularity can only mount onto a directory that already
exists in the image. Older images don't have these directories, so pull or
build a newer image. As a temporary workaround, ``--no-site-policy`` skips
the mount, but then site policy isn't enforced inside the container.

.. _ts-podman:

Podman-specific issues
----------------------

**Podman machine not running:**

If :cmd:`podman` commands fail with connection errors, make sure Podman
Desktop is running and the Podman machine is started:

.. code-block:: bash

   podman machine list
   podman machine start   # if not running, can also use GUI

**Image pull failures:**

If pulling from GHCR fails, check network connectivity and authentication:

.. code-block:: bash

   podman pull ghcr.io/nichd-bspc/llm:codex-latest

The images are public, so no authentication should be needed. If on VPN,
check for TLS interception issues (:ref:`ts-ssl-tls`).

**Architecture mismatch:**

The published images are multi-arch (``linux/amd64`` and ``linux/arm64``), and
:cmd:`launch.py` requests the host's architecture by default, so Apple Silicon
Macs run the native arm64 image. If you see a warning like this:

.. code-block:: text

   WARNING: image platform (linux/amd64) does not match the expected platform (linux/arm64)

you are probably using a locally built or custom image built for a different
architecture. Rebuild it for the host architecture (:cmd:`build.py` does this by
default), or pass a matching ``--arch`` to :cmd:`launch.py`.

.. _ts-conda:

Conda environments in containers
---------------------------------

**Symptom:** Binaries from a mounted conda environment do not work inside the
container, or packages fail to install.

Mounting conda environments only works on Linux hosts, where the environment
contains Linux binaries matching the container's architecture. On macOS, the
host conda environment contains macOS (Mach-O) binaries, which cannot run in
the Linux container; :cmd:`launch.py` detects this and refuses to mount them.

Additionally, macOS filesystems are case-insensitive, which prevents some
conda packages (like ``ncurses``) from installing even when building a Linux
env from inside the container. See :ref:`conda-only-linux` for a workaround.

On a compatible Linux host:

.. code-block:: bash

   launch.py --conda-env my-env codex

.. _ts-dry-run:

Using dry-run for debugging
---------------------------

When something is not working, :cmd:`launch.py --dry-run` prints the exact
container command that would be run, without actually running it. This is
useful for inspecting mounts, environment variables, and arguments:

.. code-block:: bash

   launch.py --dry-run codex
   launch.py --dry-run claude
   launch.py --dry-run shell

Compare the output against what you expect: are credential paths mounted
read-only? Is the selected profile correct? Is the image correct? Sensitive AWS
values are intentionally omitted from command arguments; dry-run shows only the
private temporary environment-file path, not its contents.

You can also launch a ``shell`` to poke around inside the container
interactively:

.. code-block:: bash

   launch.py shell

This mounts credentials for all agents and drops you into a bash shell
inside the container, where you can inspect the environment directly.

.. _ts-claude:

Claude Code-specific issues
---------------------------

- **Update notice:** Claude may display

    ``Update available! Run: your package manager update command``

  This is usually a false positive. The container uses the *stable* version of
  Claude Code as published to the Debian repository. To double-check you can
  run the :cmd:`/doctor` command from within Claude Code. For example, at the
  time of writing these docs, that update message was being shown but
  :cmd:`/doctor` showed the following, indicating that the current version is
  in fact the stable version:

  .. code-block:: text

     Diagnostics
     Currently running: package-manager (2.1.116)
     Commit: 9e176d077241
     Platform: linux-x64
     Package manager: deb
     Path: /usr/bin/claude
     Config install method: not set
     Search: OK (bundled)

     Updates
     Auto-updates: Managed by package manager
     Auto-update channel: latest
     Stable version: 2.1.116
     Latest version: 2.1.123

  In this case, the update is a false positive and can be ignored. Hopefully this
  will be fixed in future stable versions.

- **Copying text:** In recent versions, by default Claude Code will
  *automatically copy* text that you select. If you are used to other text
  selection mechanisms (like tmux), you can use :cmd:`/config` and change *Copy
  on select* to *false*. This will add a new entry in :file:`~/.claude.json`.

.. _ts-codex:

Codex-specific issues
---------------------

- **MCP warning about ``node_repl`` or missing ``BROWSER_USE_ACCESS_*`` variables:**

  The host's :file:`~/.codex/config.toml` is shared with the container. It may
  configure ``node_repl`` using the macOS ChatGPT app's executable under
  :file:`/Applications/ChatGPT.app`, which is unavailable inside Linux.
  This warning concerns the desktop browser/computer-use integration and does
  not by itself indicate a daemon or model connection failure. Inspect the
  ``[mcp_servers.node_repl]`` entry and run :cmd:`codex doctor` for details.
  Editing this shared config also affects Codex on the host.

- **WebSockets to HTTPS warning:** In Codex, you may see the following message:

  ``Falling back from WebSockets to HTTPS transport. stream disconnected before completion: invalid peer certificate: UnknownIssuer``

  This is usually due to setting certificates with ``--certs`` or
  ``$LLM_DEVCONTAINER_CERTS`` when they are not needed. Omit ``--certs`` and
  unset ``LLM_DEVCONTAINER_CERTS``.


- **Error loading configuration: Failed to load cloud config bundle (workspace-managed policies).**

  This is usually due to NOT setting certificates when they are in fact needed.
  Use ``--certs`` or ``LLM_DEVCONTAINER_CERTS``.

- **Refresh token was already used:**

  ``Error loading configuration: Your access token could not be refreshed because your refresh token was already used. Please log out and sign in again.``

  It is unclear exactly why this happens, but the solution is to run
  :cmd:`codex logout` locally, and then re-run :ref:`refresh` (using
  ``--remote`` if needed). This forces a refresh of the token.
