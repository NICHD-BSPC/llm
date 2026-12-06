.. _containers:

Running agents in containers
============================

**The quickest way to get started is to start with** :doc:`getting-started-codex`.

Then see :doc:`tools` for details and examples for using :ref:`refresh` and
:ref:`launch`.

The rest of this page has details and additional context on containers.


What's a container?
-------------------

A container is a lightweight, isolated collection of software. You build a
container image, which includes an operating system and whatever software you
need, and then run that image as a container.

Containers add setup overhead, but they provide strong isolation from the rest
of the system.

.. _why-containers:

Why containers for running agents?
----------------------------------

Without a container, agent tools generally have read access to the entire host
filesystem. If you have PII or sensitive information anywhere on the system, it
could potentially be exposed to agents.

Codex and Claude Code both support sandboxing. Pi and OMP do not. Even with
a sandbox, the configuration of sandboxes can be finicky, and varies by
harness. In practice, using a sandbox still requires vigilant monitoring of the
model's requests and careful management of allow/deny lists in respective
agents' config files to avoid exposing private information. With no
standardized config format, it's tricky to maintain this.

The primary challenge is that these tools usually need access to standard
binaries like :cmd:`git` and :cmd:`ls`, which are outside the working directory
and therefore if we completely restricted *all* read access, these binaries
couldn't be used.

The solution is to run them in a container. Running inside a container uses the
principle of least privilege, narrowing exposure to the mounted workspace and
the small set of config paths (here, this is done by :ref:`launch`). Tools such
as :cmd:`git` and :cmd:`ls` are installed inside the container, so the agent
does not need to read them from the host.

In practice, containers reduce the blast radius of problems caused by agents,
at the expense of additional complexity. The entire goal of this repo is to
make that additional complexity as easy to deal with as possible.

Because the container already provides isolation, Codex's own sandbox is
disabled inside the container with ``--sandbox danger-full-access``. The
container boundary replaces the built-in sandbox rather than layering on top of
it.

Another solution would be to run in a full virtual machine (VM) but this ends
up being a lot more overhead than a container, and doesn't work on a remote
system like NIH's Biowulf.

.. warning::

   These containers do NOT lock down network access -- they are primarily
   intended to lock down inappropriate filesystem access.

Podman, Docker, Singularity?
----------------------------

Docker is a popular container runtime. Docker Engine itself is open source, but
Docker Desktop (the usual way to run Docker on a Mac) requires a paid
subscription for use at larger organizations such as NIH.

Podman is a drop-in replacement for Docker with a more permissive license.
Unlike Docker, Podman does not need to run containers as root. Install Podman
Desktop to use it.

Singularity is a different container runtime. A Singularity container can be
built from a Docker or Podman container. It also does not need to run as root.
It is already available on NIH HPC; see :nih:`NIH-specific` `Biowulf's
Singularity page <https://hpc.nih.gov/apps/singularity.html>`_.


.. _images-created:

How are the images created?
---------------------------

This repo uses GitHub Actions to automatically build images on each change to
the code and tests those images (to the extent that it can, without real
credentials to test models). The workflow also runs on a daily schedule, so the
images are rebuilt regularly even when the code hasn't changed. This picks up
new releases of Codex, Claude Code, Pi, and OMP, as well as upstream package and
base-image updates.

.. note::

   You should NOT update the harnesses yourself, since as soon as you exit the
   container you'll lose those changes.

The `main workflow
<https://github.com/NICHD-BSPC/llm/tree/main/.github/workflows/main.yml>`__
builds a Podman container using the `Dockerfile
<https://github.com/nichd-bspc/llm/tree/main/Dockerfile>`__ as the
specification (which, among other things, includes installation of Codex,
Claude Code, Pi, and OMP). It saves this as a Docker Archive tarball, which is
then passed to Singularity to convert it into the Singularity Image Format (SIF).

When this happens on code in the ``main`` branch, both images are pushed to the
`GitHub Container Registry (GHCR)
<https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry>`__.

GitHub Actions publishes the Podman image to GHCR with these tags:

- ``sha-<git sha>`` points to the latest build of that commit. It can change.
- ``claude-<version>``, ``codex-<version>``, ``pi-<version>``, and
  ``omp-<version>`` are moving aliases. They point to the newest refreshed
  build of that version.
- ``claude-latest``, ``codex-latest``, ``pi-latest``, and ``omp-latest``
  point to the newest build for each harness
- ``latest`` (the newest overall build) on ``main``

The Singularity (SIF) image is published to the ``-sif`` GHCR package with the
same set of tags.

``latest`` tags
~~~~~~~~~~~~~~~

The GitHub Actions workflow rebuilds the images every day. The overall
``latest`` tag follows each successful build on ``main``. The per-harness
``<harness>-latest`` and ``<harness>-<version>`` aliases move in two cases:

- A new harness version is released.
- The image behind the alias becomes "stale" (here, no harness version updates
  in more than 1 week)

The threshold is set by ``ALIAS_REFRESH_DAYS`` in :file:`.ci/publish_tags.py`.
Successful daily builds refresh these aliases once that threshold is reached,
so system packages are updated even without a new harness release. To ship an
urgent fix immediately, a maintainer can select ``refresh_aliases`` on a manual
workflow run.

:ref:`launch` uses the per-harness alias by default (for example,
``codex-latest``). Therefore, you must pull a new image when the staleness
threshold is reached or a harness releases a new version. With Podman, the launcher does this
for you: it runs ``podman run --pull=newer``, which pulls when the registry has
a different image than the local one. When you are offline, Podman uses the
local image. To pull every time, use ``--pull``.

To use the daily build, use ``--tag latest``. With Podman, add ``--pull`` to
refresh a local copy. A version tag such as ``codex-0.125.0`` fixes the harness
version but not the image contents. To get reproducible contents, use a
registry digest, for example::

   launch.py --backend podman --image-name ghcr.io/nichd-bspc/llm@sha256:… codex
   launch.py --backend singularity --sif-path oras://ghcr.io/nichd-bspc/llm-sif@sha256:… codex

For Singularity, you can also use a downloaded local SIF. ``--pull`` works
only with Podman. Singularity manages its own registry cache.

The GitHub Actions container workflow builds native ``linux/amd64`` and
``linux/arm64`` images and publishes them under a single multi-arch tag, so
Podman on an Apple Silicon Mac pulls the native arm64 image automatically. The
Singularity SIF is built from the amd64 image only.

The GitHub Actions workflow first builds and tests the Podman image, then
derives the version tags by running the built container and reading ``claude
--version``, ``codex --version``, ``pi --version``, and ``omp --version``. The
Singularity phase then converts that same tested Podman image into a SIF
artifact.

The workflow also sets ``org.opencontainers.image.source`` to the GitHub
repository URL so the GHCR package stays linked to the repository and inherits
its permissions and visibility.

Running containers without ``launch.py``
----------------------------------------

You can use the containers outside the context of :ref:`launch` like
this to get a bash shell, from which you can start one of the agents:

.. code-block:: bash

   podman run --rm -it ghcr.io/nichd-bspc/llm

.. code-block:: bash

   singularity exec oras://ghcr.io/nichd-bspc/llm-sif:latest bash

.. warning::

   This will not mount the credentials properly.

   Singularity will **automatically mount your entire home directory** unless
   you use ``--no-home`` and will **expose all env vars** unless you also use
   ``--cleanenv``.

   Consider using the output of :cmd:`launch.py --dry-run shell` as a starting
   point for composing your own commands, since that shows all of the mounts
   and environment variable exports needed.


.. _container-notes-terminology:

Terminology
-----------

Throughout these docs we use the terms *local*, *remote*, *host*, and *native*.

- Local: the machine where you are logging in with a web browser, for example a
  laptop or desktop
- Remote: a host in a data center, such as Biowulf, without that browser-based
  flow available
- Host: the system running Podman/Docker/Singularity
- Native: running an agent tool directly on the host rather than inside a container

For example:

+------------+--------------------------------+---------------+--------+-------+
| Machine    | Running                        | Native?       | Local? | Host  |
+============+================================+===============+========+=======+
| Mac laptop | Codex in Podman container      | containerized | local  | macOS |
+------------+--------------------------------+---------------+--------+-------+
| Biowulf    | Codex in Singularity container | containerized | remote | Linux |
+------------+--------------------------------+---------------+--------+-------+
| Mac laptop | Codex installed on macOS       | native        | local  | N/A   |
+------------+--------------------------------+---------------+--------+-------+
| Biowulf    | Codex installed on Linux       | native        | remote | N/A   |
+------------+--------------------------------+---------------+--------+-------+

.. _container-notes-login-model:

Login model
-----------

This section explains why :ref:`refresh` exists.

In browser-based single sign-on flows like those used here, the browser must be
able to redirect to a specific localhost port that a tool is listening on in
order for the tool to detect that login was successful and then save a local
file to persist that information. For example:

- For Codex, :cmd:`codex login` opens a browser to
  ``https://auth.openai.com/log-in``, then waits for a localhost redirect to
  a specific port and when it receives it, saves credentials to
  :file:`~/.codex/auth.json`
- For Claude, :cmd:`aws sso login` opens a browser to the configured page
  (e.g., :nih:`NIH-specific` ``https://nih.awsapps.com/start``), then waits for
  a localhost redirect to a specific port and when it receives it, saves
  credentials under :file:`~/.aws/sso`

This does not work cleanly inside a container. The container does not have a
GUI (and therefore no browser). If you paste the login URL into a browser
running on the host, the browser redirects to the *host's* localhost rather
than the *container's* localhost. So the callback never reaches Codex inside the
isolated container. . . and it waits indefinitely.

The same issue exists on remote systems. If you run :cmd:`codex login` on
a remote system, it helpfully prints a URL to visit. If you paste that into
a local browser and log in, the website redirects to your *local* machine. But
Codex is still listening inside the container on the *remote* machine. The
redirect never reaches the remote, let alone inside the container on the
remote, so login cannot complete there either.

Port forwarding and tunneling can work around this, but it gets awkward.
Copying the relevant credential files is simpler.

:ref:`refresh` automates this. Locally, it is just running :cmd:`codex login`
and :cmd:`aws sso login` (but only if you're not already logged in). It knows
what files need to be transported to the remote host (see :doc:`config-files`
for these) and takes care of the ``rsync`` commands for that as well.

For AWS/Bedrock specifically, :ref:`refresh` does not copy the
:file:`~/.aws/sso` token cache to the remote. Instead it creates and syncs the
:file:`~/.aws/llm-export` managed bundle, containing only the managed profile
config and current short-lived role credentials. See :ref:`config-aws-export`
for how that mechanism works.

Because the remote runs entirely off these exported credentials and cannot
refresh them independently, they expire on the usual STS schedule (typically ~1
hour) and you must re-run :ref:`refresh` to push fresh ones; see the warning in
:doc:`aws-sso`.

Note that this mechanism of copying credentials to other systems is also one of
the approaches suggested in the `Codex auth documentation
<https://developers.openai.com/codex/auth#fallback-authenticate-locally-and-copy-your-auth-cache>`_.

Refreshing credentials without stopping container
-------------------------------------------------

You must refresh credentials *outside the container* (see
:ref:`container-notes-login-model`). Updates to the credential file are visible
through the managed directory mount, so you do not normally need to recreate
the container. An SDK or agent may retain cached credentials
until its normal refresh point. Retry the request after refreshing; if it still
uses expired credentials, restart the agent process. See
:ref:`ts-credentials-expired` for the recovery steps.


.. _container-notes-persistent-mounts:

Mounts and config
-----------------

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

AWS visibility is determined separately when Bedrock is enabled:

- Managed ``llm-export``: only :file:`~/.aws/llm-export`, read-only. Other
  profiles and the local SSO cache are not visible.
- Explicit ``AWS_PROFILE``: all of :file:`~/.aws`, read-only, because arbitrary
  profiles may depend on files throughout that directory.
- Static environment credentials: no AWS filesystem mount.

Static AWS secrets and Bedrock bearer tokens are supplied to the runtime through
a mode-``0600`` temporary environment file, not ``--env KEY=VALUE`` command
arguments. Ordinary environment settings such as ``AWS_REGION`` remain normal
runtime arguments.

If you regularly mount the same extra paths, set
``LLM_DEVCONTAINER_MOUNTS`` to a shell-style list of mount specs using the same
format as ``--mount``. For example:

.. code-block:: bash

   export LLM_DEVCONTAINER_MOUNTS="$HOME/data $HOME/.gitconfig:/home/devuser/.gitconfig:ro"

The user inside the container is called ``devuser``, and the home directory is
created at :file:`/home/devuser` inside the container image.

Site policy directories (:file:`/etc/claude-code`, :file:`/etc/codex`) are
mounted read-only when they exist on the host; see :ref:`site-policy`.

.. _singularity-isolation:

Singularity isolation
~~~~~~~~~~~~~~~~~~~~~

By default, Singularity/Apptainer brings in a lot of the host: your home
directory, :file:`/tmp`, the current directory, admin-configured bind paths,
and sometimes every host filesystem. It will also add any mounts listed in
``SINGULARITY_BIND``-style environment variables (``SINGULARITY_BINDPATH``,
``APPTAINER_BINDPATH``, etc). On :nih:`NIH-specific` Biowulf, for example, some
modules set these when loaded and running :file:`launch.py` would otherwise
implicitly mount all of those directories.

The default behavior does allow admin-configured bind paths while restricting
other implicit mounts. Specifically:

- ``--contain`` stops the host home directory and :file:`/tmp` from being
  mounted.

- ``--no-mount hostfs,cwd`` disables:

  - ``hostfs``: every host filesystem, if the site config sets ``mount hostfs = yes``
  - ``cwd``: the implicit current-directory mount (it's already mounted
    explicitly by :file:`launch.py`)

  Admin ``bind path`` entries in
  :file:`singularity.conf`/:file:`apptainer.conf` remain enabled by default
  (for example, :file:`/etc/hosts` may be required for a container to function
  correctly and so would be set here by the site admin).

- ``--cleanenv`` stops the host environment from being copied into the
  container.

- ``--pid`` and ``--ipc`` give the container its own process and IPC
  namespaces.

- ``SINGULARITY_BIND``, ``SINGULARITY_BINDPATH``, ``SINGULARITY_MOUNT`` and
  their ``APPTAINER_`` equivalents are removed from the environment that
  :cmd:`singularity` itself runs with, so they can't add mounts. A warning
  lists any that were set that were subsequently ignored.

- ``--allow-host-binds`` keeps the bind variables ``SINGULARITY_BINDPATH`` etc
  from your environment.

- ``--no-site-binds`` disables admin ``bind path`` entries for more isolation.

The two flags are independent. Neither re-enables ``hostfs``, ``cwd``, the host
home directory, or :file:`/tmp`. If you want to include more, add them
explicitly with ``--mount`` or use ``LLM_DEVCONTAINER_MOUNTS``.

See the Apptainer docs on `bind paths and mounts
<https://apptainer.org/docs/user/latest/bind_paths_and_mounts.html>`__ and
`configuration files
<https://apptainer.org/docs/admin/latest/configfiles.html>`__ for background.

.. _conda-only-linux:

Conda envs only work on Linux
-----------------------------

The container is a Linux container. If the host is also Linux with a matching
architecture (like NIH's Biowulf) you can mount directories into the container
using ``--path-prepend`` or ``--conda-env``. This is a convenient way to
provide development tools, like everything inside a conda environment, inside
the container without needing to change the image.

.. code-block:: bash

   launch.py \
     --conda-env ~/miniconda3/envs/env-to-use \
     --mount ~/data/examples \
     codex

On a macOS host, there are two problems:

1. **macOS binaries can't run in a Linux container.** A conda env created on
   macOS contains Mach-O executables, which Linux can't run regardless of CPU
   architecture. :cmd:`launch.py --conda-env` detects this and refuses to
   mount such an env.
2. **The macOS filesystem is not case-sensitive** (by default). So you can't
   simply build a Linux env from inside a container onto the macOS
   filesystem: common conda packages, like ``ncurses``, rely on case-sensitive
   filenames and will fail to install. This is a property of the host
   filesystem, so a container running on a macOS host is still affected by it.
   Many tools depend on ``ncurses``.

There is a workaround, but it's not straightforward...

Workaround for using conda on macOS
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

One workaround is to not use a container at all. This is risky since it exposes
the rest of the machine. You may want to carefully construct a config file in
the local directory (:file:`.codex` or :file:`.claude`) with appropriate
permissions to lock down the sandbox.

Another workaround is to create a case-sensitive volume on macOS and get it
into the running container.

.. warning::

   This workaround is not straightforward, but it's mostly a one-time setup and
   it does work.

**1. Make a case-sensitive volume (one-time setup).**

First, create a new volume on macOS that *is* case sensitive:

- Open Disk Utility (:file:`/Applications/Utilities/Disk Utility`)
- Select your APFS container in the sidebar
- Click + (*Add Volume*)
- Set the format to *APFS (Case-sensitive)*
- Name it (e.g., ``devel``) and click Add
- The new volume mounts at :file:`/Volumes/devel`

**2. Re-initialize podman (every restart of Podman).**

Next, we need to tell Podman about that new volume, and get it mounted in the
podman machine. The podman machine is the VM used by Podman to emulate Linux --
it's sort of the parent container of the normal containers we use. We do this
by re-making the podman machine, including its default mounts but also our new
one (you'll need to change your volume name to the one you created above):

.. warning::

   ``podman machine rm --force`` deletes the Podman VM **including all pulled
   images, containers, and volumes** (e.g. the agentsview data volume). Images
   will be re-downloaded on next launch.

.. code-block:: bash

  # Re-initialize the podman machine with our new mount. Needs to happen every
  # time Podman Desktop is restarted.
  podman machine stop
  podman machine rm --force
  podman machine init \
    --volume /Users:/Users \
    --volume /private:/private \
    --volume /Volumes/devel:/Volumes/devel
  podman machine start

**In our experience this needs to be re-run every time Podman Desktop
restarts**, because Podman Desktop uses default mounts that do not include our
custom one. There does not appear to be a config file we can change to make
this more permanent. Check with :cmd:`podman machine inspect` whether
:file:`/Volumes/devel` is still listed before re-running.

**3. Install conda on the case-sensitive volume (one-time setup).**

Here is how to create and mount the right directories to be able to install
a version of conda to that case-sensitive directory, using the Linux container.
This effectively creates a Linux-usable conda installation we can use
to create Linux environments (matching the container's architecture). Note that this method makes separate
cache and conda dirs to mount into the container's home directory to avoid
contaminating the host's directories.

This command:

- creates directories to be used by conda and mounts them
- mounts the case-sensitive volume
- runs the container using :cmd:`shell`, and effectively sending an in-line
  bash script with ``bash -c ...`` that performs the Miniforge installation
  from the `Miniforge docs <https://github.com/conda-forge/miniforge>`__.
- exits the container when done

.. code-block:: bash

   # install miniforge on case-sensitive volume, using container
   mkdir -p ~/.devcontainer/.{cache,conda}
   launch.py \
     --mount ~/.devcontainer/.conda:/home/devuser/.conda \
     --mount ~/.devcontainer/.cache:/home/devuser/.cache \
     --mount /Volumes/devel \
     shell \
     bash -c ' \
     curl -fSsL "https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-$(uname)-$(uname -m).sh" \
     > /Volumes/devel/miniforge.sh && \
     bash /Volumes/devel/miniforge.sh -p /Volumes/devel/miniforge -u -b -s '

**4. Create environments (as needed).**

Now that conda is installed, for conda env creation and maintenance you can use
the following:

.. code-block::

   # launch a shell for conda maintenance
   launch.py \
     --mount ~/.devcontainer/.conda:/home/devuser/.conda \
     --mount ~/.devcontainer/.cache:/home/devuser/.cache \
     --mount /Volumes/devel \
     --path-prepend /Volumes/devel/miniforge/bin \
     shell

If you're working in a project directory on the regular macOS filesystem and
want a case-sensitive env you can let an agent use:

.. code-block::

   # single command for creating an env
   launch.py \
     --mount ~/.devcontainer/.conda:/home/devuser/.conda \
     --mount ~/.devcontainer/.cache:/home/devuser/.cache \
     --mount /Volumes/devel \
     --path-prepend /Volumes/devel/miniforge/bin \
     shell conda create -p /Volumes/devel/proj-env --file requirements.txt


**5. Using environments (routine usage).**

Now whenever you run an agent, provide that path to ``--conda-env``. In this
example for testing, we're running :cmd:`codex exec` to just run that prompt
and then exit, but running the agent as normal will allow it to use that conda
env.

.. code-block::

   # routine usage
   launch.py \
     --conda-env /Volumes/devel/proj-env \
     codex exec "what version of pandas do I have installed, and what directory is it in?"
