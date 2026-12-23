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

Anything passed to a container runtime as a command-line argument is easy to
leak: other users on a shared host can see it in ``ps``, it appears in
``--dry-run`` output you might paste into a bug report, and it can end up in
shell history. So :cmd:`launch.py` gives values that look like secrets to the
runtime through a private temporary file instead, and keeps ordinary settings
such as ``AWS_REGION`` as normal arguments where they are easy to inspect. The
exact rule for what counts as a secret is in :ref:`launch-sensitive-values`.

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

Admin bind paths are kept because sites use them for things a container may
need to work at all (such as :file:`/etc/hosts`); everything else is something
you should ask for explicitly, with ``--mount``, rather than inherit from
whatever modules happen to be loaded.

See the Apptainer docs on `bind paths and mounts
<https://apptainer.org/docs/user/latest/bind_paths_and_mounts.html>`__ and
`configuration files
<https://apptainer.org/docs/admin/latest/configfiles.html>`__ for background.

.. _isolation-podman-rootless:

Podman rootless mode
--------------------

:cmd:`launch.py` expects Podman to be rootless, and warns if it is not (see
:ref:`ts-podman-rootful`). One reason is file ownership; the other is security.

In rootless mode, with the user mapping :cmd:`launch.py` uses, root inside the
container maps to an unprivileged ID outside it. In rootful mode
there is no such mapping: root inside the container is also root outside it,
although with reduced capabilities. In both modes, agents run as an ordinary
user (UID 1000) without passwordless sudo. The difference matters if an agent
manages to become root in the container and then escapes from it.

- **On Linux**, that could mean root on the host, rather than roughly the access
  your own user has.
- **On macOS**, it means root in the Podman machine (a Linux VM), not on the Mac.
  But since the VM's default user can normally become root with :cmd:`sudo`.

On macOS, the Podman machine also shares :file:`/Users` with the VM by default.
Containers only see what is mounted into them, but an agent that escapes into
the VM could probably read and write your home directory with your permissions,
in either mode. That includes files like :file:`~/.ssh` and :file:`~/.zshrc`,
and changing the latter could run code on the Mac itself. So treat an escape
into the VM as a compromise of your Mac user account. It would take a bug in the
kernel or container runtime to go this far, so keep Podman and its machine up
to date.

Sharing less than your home directory with the VM is not currently practical.
:cmd:`launch.py` mounts :file:`~/.claude.json`, which is a single file directly
in your home directory, and creates temporary directories there. Plus, Podman
Desktop does not support configuring mounts though the GUI.

.. _isolation-startup:

What :cmd:`launch.py` does at startup
-------------------------------------

For example, for :cmd:`launch.py codex` on a Mac:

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

For other harnesses the same steps apply with their own config paths and
variables; see :ref:`credentials-and-mounts` and :ref:`launchenv`. For Claude
Code, the launcher also makes sure its config files exist first; see
:ref:`ref-config-claude`.

.. _isolation-codex-daemon:

Per-container Codex daemon
--------------------------

Codex runs agent sessions in a background :cmd:`codex app-server` daemon. For
:cmd:`launch.py codex` and :cmd:`launch.py shell`, each container gets its own
daemon, which runs the image's own Codex build. The launcher does this by
overlaying the daemon's directories in :file:`~/.codex` (which daemon build to
run, process IDs, and control sockets) with temporary per-container
directories. This avoids Codex trying to use the host's version of the daemon
or trying to re-install it on every single launch, but still allows the daemon
to be available within the container, including for :cmd:`codex agents`. Separate
containers have separate daemons. The temporary directories are removed when
the launcher exits.

.. _isolation-limits:

Limits of the isolation
-----------------------

The container narrows what an agent can *read and write on the filesystem*.
It is not a complete sandbox. In particular:

- **No network restriction.** The agent can reach anything the host can,
  including internal services. Anything it can read, it can send somewhere.
- **Config directories are read-write.** :file:`~/.codex`, :file:`~/.claude`,
  :file:`~/.claude.json`, :file:`~/.pi` and :file:`~/.omp` are mounted
  read-write so that logins, settings and sessions persist (see
  :ref:`credentials-and-mounts`). An agent can therefore change its own host
  configuration: add hooks, MCP servers, or global instructions
  (:file:`AGENTS.md`, :file:`CLAUDE.md`). Those changes also take effect the
  next time you run that agent *natively*, outside any container. Review
  changes to these directories if you also run agents natively.
- **Credentials carry your full role.** The exported AWS credentials have all
  the permissions of your SSO role (for example PowerUser), not just Bedrock,
  until they expire; see :ref:`aws-credential-flow`. Codex's
  :file:`auth.json` lets the agent act as you on ChatGPT.
- **The working directory and extra mounts are writable** unless you protect
  them with ``--ro``, ``--mask`` or ``--global-read-only`` (see
  :ref:`mount-and-protect-files`). This includes environments mounted with
  ``--conda-env`` that live outside the working directory.
- **A container is not a virtual machine.** A bug in the kernel or container
  runtime could let an agent escape. Rootless Podman limits the damage; see
  :ref:`isolation-podman-rootless`.
- **Escape hatches are yours to use.** ``--mount``, ``--allow-host-binds``,
  ``--no-site-policy`` and admin ``bind path`` entries on Singularity hosts
  all widen what the container sees. :cmd:`launch.py --dry-run` shows the
  final set.
