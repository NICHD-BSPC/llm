.. _container-notes-persistent-mounts:

Isolation and mounts
====================

The goal of a container is to isolate it from the rest of the system. But in
order to be useful, we need to allow *some* parts of the system into the
container. For example, we need to provide credentials to an agent running inside
a container, and we typically want to add the current working directory inside
the container so that we can work on the files there.

We can mount files from the host into the container when first starting the
container by giving a source location on the host and an intended destination
path inside the container. The :ref:`launch` script does this automatically for
the working directory and the credential files, and allows you to specify
additional paths if needed with ``--mount``.

The host's home directory is not mounted. Even though Singularity mounts it by
default, this setup specifically disables that behavior to reduce exposure.

Only the credentials and config needed for each tool is mounted -- unless you
call :ref:`launch` with ``shell`` which will mount the agent config paths for all
supported tools.

Which AWS files are visible depends on the credential mode; see
:ref:`credentials-and-mounts`. Extra mounts and read-only protection are
covered in :ref:`mount-and-protect-files`, and the user inside the container
and site policy directories in :ref:`credentials-and-mounts`.

Secrets
-------

Static AWS secrets and Bedrock bearer tokens are supplied to the runtime through
a mode-``0600`` temporary environment file, not ``--env KEY=VALUE`` command
arguments. Ordinary environment settings such as ``AWS_REGION`` remain normal
runtime arguments.

.. _singularity-isolation:

Singularity isolation
---------------------

By default, Singularity/Apptainer brings in a lot of the host: your home
directory, :file:`/tmp`, the current directory, admin-configured bind paths,
and sometimes every host filesystem. It will also add any mounts listed in
``SINGULARITY_BIND``-style environment variables (``SINGULARITY_BINDPATH``,
``APPTAINER_BINDPATH``, etc). On some HPC systems, for example, some
modules set these when loaded and running :file:`launch.py` would otherwise
implicitly mount all of those directories.

The default behavior allows admin-configured bind paths while restricting other
implicit mounts. The flags that do this (``--contain``, ``--no-mount``,
``--cleanenv`` and others) are listed in :ref:`launch-singularity-flags`.

The ``--allow-host-binds`` and ``--no-site-binds`` flags are independent. Neither re-enables ``hostfs``, ``cwd``, the host
home directory, or :file:`/tmp`. If you want to include more, add them
explicitly with ``--mount`` or use ``LLM_DEVCONTAINER_MOUNTS``.

See the Apptainer docs on `bind paths and mounts
<https://apptainer.org/docs/user/latest/bind_paths_and_mounts.html>`__ and
`configuration files
<https://apptainer.org/docs/admin/latest/configfiles.html>`__ for background.

.. _isolation-startup:

What ``launch.py`` does at startup
----------------------------------

For example, for ``launch.py codex`` on a Mac:

- :cmd:`launch.py` detects that Podman is the appropriate container runtime.
- Podman downloads the image hosted by this repo, which already has Codex
  installed, and starts a container from it.
- The current working directory is mounted into the container.
- Your :file:`~/.codex` directory (which contains :file:`auth.json`) is mounted
  too, so the isolated Codex instance can log in. This is how it knows it's
  you.
- Codex is started with ``--sandbox danger-full-access``, effectively
  disabling Codex's own sandbox because the container provides isolation (see
  :ref:`why-containers`).
- Exiting Codex exits the container.

For other harnesses the same steps apply with their own config paths; see
:ref:`credentials-and-mounts`. For Claude Code, if you had no previous config,
the launcher also creates an empty :file:`~/.claude.json` (``{}``) and
:file:`~/.claude` directory, and passes through host variables starting with
``CLAUDE_CODE`` or ``ANTHROPIC``.

.. _isolation-codex-daemon:

Per-container Codex daemon
--------------------------

Codex runs agent sessions in a background ``codex app-server`` daemon. For
``launch.py codex`` and ``launch.py shell``, each container gets its own
daemon, which runs the image's own Codex build. The launcher does this by
overlaying the daemon's directories in :file:`~/.codex` (which daemon build to
run, process IDs, and control sockets) with temporary per-container
directories. This avoids Codex trying to use the host's version of the daemon
or trying to re-install it on every single launch, but still allows the daemon
to be available within the container, including for ``codex agents``. Separate
containers have separate daemons. The temporary directories are removed when
the launcher exits.
