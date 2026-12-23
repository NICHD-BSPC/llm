.. _troubleshooting:

Troubleshooting
===============

This page collects common issues and how to diagnose them. If you have an error
message, search this page for it.

.. _ts-general-checks:

General checks
--------------

Are the scripts on your PATH?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

``-bash: launch.py: command not found``

``-bash: refresh.py: command not found``

:file:`launch.py` must be available on every machine where you run containers
(local and remote). :file:`refresh.py` is only needed on the local machine.

.. code-block:: bash

   which launch.py    # should print a path
   which refresh.py   # local machine only

If either command prints nothing, add the directory containing the scripts to
your ``PATH`` (see :ref:`getscripts`), or call the script by its full path.

On a remote system it is easy to forget to download :file:`launch.py` or to
put it somewhere that is not on the ``PATH``.

Are required environment variables set?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Many problems come down to missing or incorrect environment variables.

For example if ``PI_USE_BEDROCK`` is not available or not set to ``1``, then
Bedrock models will not be available. 

Check the critical ones (on **each** system you are running containers on):

.. code-block:: bash

   # Any Bedrock agent (Claude Code, Pi, OMP)
   echo $AWS_PROFILE               # locally: your SSO source profile. Remote: empty
   echo $AWS_REGION                # your region, e.g. us-east-1

   # For Claude Code
   echo $CLAUDE_CODE_USE_BEDROCK   # should be 1

   # For Pi with Bedrock
   echo $PI_USE_BEDROCK            # should be 1

   # For OMP with Bedrock
   echo $OMP_USE_BEDROCK           # should be 1

If any of these are wrong, fix them in your :file:`~/.bashrc` (or equivalent)
and source it or open a new terminal. See :ref:`env-aws-profile` for where
``AWS_PROFILE`` should and should not be set.

Do the credential files exist?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Credential errors in Bedrock are normal and are fixed by running
:ref:`refresh`.

However if the issue persists, or you get credential errors for Codex, check
that these exist:

.. code-block:: bash

   # Codex
   ls ~/.codex/auth.json

   # Managed AWS export (any Bedrock agent)
   ls ~/.aws/llm-export/config
   ls ~/.aws/llm-export/credentials.json

   # Claude Code config
   ls ~/.claude.json
   ls -d ~/.claude

If :file:`~/.codex/auth.json` or the :file:`~/.aws/llm-export` files are
missing, run :ref:`refresh` to create them. For :file:`~/.claude.json` and
:file:`~/.claude`, see :ref:`ref-config-claude`.

.. _ts-container-runtime:

Container runtime not found
---------------------------

**Symptom:** ``missing command 'podman' in PATH`` or ``missing command
'singularity' in PATH``.

Podman (Mac)
~~~~~~~~~~~~

- Install `Podman Desktop <https://podman-desktop.io/>`__ and make sure it is
  running. The Podman CLI requires the Podman machine to be started.
- Verify: :cmd:`podman --version`

Singularity (Linux / HPC)
~~~~~~~~~~~~~~~~~~~~~~~~~

Singularity is typically provided as a module on HPC systems, and may not be
available on login nodes. On :nih:`NIH-specific` Biowulf, get an interactive
node first, then load the module:

.. code-block:: bash

   sinteractive
   module load singularity
   singularity --version

On other hosts, see :ref:`run-on-remote-host`.

.. _ts-image-not-found:

Container image not found
-------------------------

**Symptom:** ``podman image '...' not found`` or ``singularity image '...'
not found``.

Podman
~~~~~~

The default image is pulled automatically on first use. If you specified
a custom ``--image-name``, make sure you have either built it locally with
:ref:`build` or that it is available on the registry.

For forcing a pull or choosing a different tag, see :ref:`choose-image-version`.
If the pull itself fails, see *Image pull failures* in :ref:`ts-podman`.

Singularity
~~~~~~~~~~~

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

      refresh.py --remote HOST

3. You do **not** normally need to recreate the container. Updates are visible
   through the managed directory mount. SDKs may cache credentials until their
   normal refresh point, so this does not guarantee that every already-running
   agent uses the new value immediately.

4. Re-send your last prompt after refreshing.

5. If the agent continues to use expired credentials, stop and restart only the
   agent process inside the container. In an interactive shell this means exit
   and start the agent again; if the agent is the container's main process,
   exit and rerun :cmd:`launch.py`.

Check managed credential permissions without displaying secrets
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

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

"Managed AWS profile llm-export is invalid" or "AWS_PROFILE must be set"
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:cmd:`launch.py` found a managed bundle it can't use (expired, wrong
permissions, or edited), or found no AWS credentials at all. Run
:cmd:`refresh.py` on the local machine (with ``--remote HOST`` if launching
remotely). See :ref:`aws-auth-modes` for what it checks.

Codex login failures
~~~~~~~~~~~~~~~~~~~~

:cmd:`refresh.py` calls :cmd:`codex login` under the hood. If this fails,
verify that Codex is installed locally:

.. code-block:: bash

   which codex
   codex --version

If Codex is not installed, follow the local install steps in
:ref:`startcodex`.

AWS SSO login failures
~~~~~~~~~~~~~~~~~~~~~~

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

Credentials not arriving on remote
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

:cmd:`refresh.py --remote HOST` uses :cmd:`rsync` over SSH. If credentials
do not appear on the remote:

- Verify you can SSH to the host without errors: :cmd:`ssh HOST hostname`
- Check that :cmd:`rsync` is available locally: :cmd:`which rsync`
- If the remote username differs from your local one, pass ``--user``.
- Use ``--show-files`` to see what would be transferred:

  .. code-block:: bash

     refresh.py --show-files

- ``push to HOST failed (rsync exit ...; not on VPN?)`` means the local
  refresh succeeded but the host could not be reached. Connect (e.g. to VPN)
  and rerun.

Environment variables not set on remote
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Environment variables exported in your *local* :file:`~/.bashrc` are not
available on the remote host. You must also add the relevant exports
(``CLAUDE_CODE_USE_BEDROCK``, ``AWS_REGION``, model defaults, etc.) to the
**remote** :file:`~/.bashrc`.

Leave ``AWS_PROFILE`` **unset** on the remote. When the managed bundle under
:file:`~/.aws/llm-export` is valid there, :file:`launch.py` uses the
``llm-export`` profile automatically (see :ref:`env-aws-profile`).

If you use :cmd:`sinteractive` on Biowulf, note that the interactive node
inherits the login node's environment, so exporting in :file:`~/.bashrc` on
Biowulf is sufficient.

.. _ts-singularity:

Singularity-specific issues
---------------------------

File permission errors
~~~~~~~~~~~~~~~~~~~~~~

Singularity maps your host UID into the container. If files inside the
container are owned by a different user, you may get permission errors. This
usually happens when using a custom SIF built with different user
assumptions. The default image uses ``devuser`` (UID 1000), and
:cmd:`launch.py` handles the mapping.

Module not loaded
~~~~~~~~~~~~~~~~~

See :ref:`ts-container-runtime`.

Host directories are missing inside the container
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you see a warning like::

   WARNING: Ignoring host bind variables SINGULARITY_BINDPATH; their mounts will not be applied.

it means :cmd:`launch.py` removed bind variables from your environment on
purpose (see :ref:`singularity-isolation`) to avoid implicitly mounting paths
inside the container. Site modules sometimes set these variables. However
admin-configured paths (``bind path`` in :file:`singularity.conf` or
:file:`apptainer.conf`) remain enabled by default. Options:

- Mount just the paths you need: :cmd:`launch.py --mount /data/project codex`, or
  set them in ``LLM_DEVCONTAINER_MOUNTS``.
- Keep your bind variables: :cmd:`launch.py --allow-host-binds codex`. If you
  don't know what's in those bind variables, you may be exposing more than you
  think.

Use ``--dry-run`` to see exactly which variables are removed (shown as
:cmd:`env -u ...`) and the final ``--no-mount`` value.

"mount point does not exist" for :file:`/etc/claude-code` or :file:`/etc/codex`
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Site policy directories are mounted at the same path in the container (see
:ref:`site-policy`). Singularity can only mount onto a directory that already
exists in the image. Older images don't have these directories, so pull or
build a newer image. As a temporary workaround, ``--no-site-policy`` skips
the mount, but then site policy isn't enforced inside the container.

.. _ts-podman:

Podman-specific issues
----------------------

Podman machine not running
~~~~~~~~~~~~~~~~~~~~~~~~~~

If :cmd:`podman` commands fail with connection errors, make sure Podman
Desktop is running and the Podman machine is started:

.. code-block:: bash

   podman machine list
   podman machine start   # if not running, can also use GUI

.. _ts-podman-rootful:

Podman is running in rootful mode
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

**Symptom:** :cmd:`launch.py` prints ``WARNING: Podman is running in rootful
mode``. Inside the container, mounted files such as :file:`~/.claude` belong to
an unexpected user and group, for example ``501 dialout``.

:cmd:`launch.py` maps your host user to the container user (UID 1000), so that
the container user owns the files you mount. This only works when Podman is
rootless. In rootful mode the host's numeric IDs show up unchanged: 501 is
typically the first user on a Mac, and 20 is the ``staff`` group on macOS but
``dialout`` in the container's Ubuntu. Agents may then be unable to read their
config or credentials.

Rootful mode also weakens isolation, especially on Linux; see
:ref:`isolation-podman-rootless`.

To check, run the following. It prints ``false`` in rootful mode:

.. code-block:: bash

   podman info --format '{{.Host.Security.Rootless}}'

To switch the Podman machine to rootless mode on a Mac:

.. code-block:: bash

   podman machine stop
   podman machine set --rootful=false
   podman machine start

Or in Podman Desktop, go to *Settings > Resources*, stop the machine, edit it,
and turn off *Machine with root privileges* (labels can vary by version).

.. note::

   Rootful and rootless modes store images, containers, and volumes separately.
   Existing ones are not deleted, but are hidden until you switch back. The next
   launch downloads the image again.

On Linux, run :cmd:`launch.py` as your regular user rather than with
:cmd:`sudo`.

After switching, :cmd:`ls -ld ~/.claude` in :cmd:`launch.py shell` should show
the owner as ``devuser`` or ``ubuntu`` (both are UID 1000). The group may be
``nogroup``, which is expected.

Image pull failures
~~~~~~~~~~~~~~~~~~~

If pulling from GHCR fails, check network connectivity and authentication:

.. code-block:: bash

   podman pull ghcr.io/nichd-bspc/llm:codex-latest

The images are public, so no authentication should be needed. If on VPN,
check for TLS interception issues (:ref:`ts-ssl-tls`).

Architecture mismatch
~~~~~~~~~~~~~~~~~~~~~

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

Mounting conda environments only works on Linux hosts with a matching
architecture. On macOS, :cmd:`launch.py` refuses to mount host environments,
and building a Linux env on the host filesystem fails because it is
case-insensitive. See :ref:`conda-only-linux` for the Linux usage and the macOS
workaround.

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

- **Logged in on the Mac, but not in the container:** On macOS the login is in
  the Keychain, which the container cannot read. Run :cmd:`/login` once inside
  the container, or use a token; see :ref:`claude-login`.

- **Update notice:** Claude may display

    ``Update available! Run: your package manager update command``

  This is usually a false positive. The container uses the *stable* version of
  Claude Code as published to the Debian repository. To double-check, run
  :cmd:`/doctor` within Claude Code and compare these two lines:

  .. code-block:: text

     Currently running: package-manager (X.Y.Z)
     Stable version: X.Y.Z

  If the versions match, you are on the stable release and can ignore the
  notice. To get a newer version, use a newer image; see
  :ref:`choose-image-version`.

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
  :file:`/Applications/ChatGPT.app`, which is not mounted into the container
  (and probably wouldn't be useable by the Linux container anyway). This
  warning concerns the desktop browser/computer-use integration and does not by
  itself indicate a daemon or model connection failure. Inspect the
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

.. _ts-pi-omp:

Pi- and OMP-specific issues
---------------------------

- **Bedrock model not found or access denied:** :nih:`NIH-specific` choose
  Bedrock models whose IDs start with ``us.``.
- **ChatGPT Enterprise models missing or expired in Pi:** see
  :ref:`pi-auth-reload`. In OMP, run :ref:`refresh` and restart
  :cmd:`launch.py omp`; see :ref:`config-omp`.

macOS Shortcut issues
---------------------

* **Running the shortcut does not display the macOS notifications:** check to
  see if you have Do Not Disturb mode on, which suppresses notifications.
