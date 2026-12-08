.. _conda-only-linux:

Use conda environments
======================

On Linux
--------

The container is a Linux container. If the host is also Linux with a matching
architecture (like NIH's Biowulf) you can mount conda environments into the
container using ``--path-prepend`` or ``--conda-env``. This is a convenient way
to provide development tools, like everything inside a conda environment,
inside the container without needing to change the image or install anything.

.. code-block:: bash

   launch.py --conda-env my-env codex

Like normal :cmd:`conda activate`, ``--conda-env`` accepts either a path to an
environment (anything containing a ``/``) or the name of an environment listed
by :cmd:`conda env list`. The environment is mounted into the container at the
same path as on the host (unless it is already inside the working directory),
and its :file:`bin` directory is prepended to ``PATH`` inside the container.

(``--path-prepend`` is different: it takes a path *relative to the working
directory* and does not add a mount.)

Add the environment to :file:`.gitignore` if it is inside the working
directory. Agents search with :cmd:`rg`, which respects :file:`.gitignore`, so
this stops them from wading through the hundreds of thousands of files in
a typical env.

On macOS
--------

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

Step 1. Make a case-sensitive volume (one-time setup)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

First, create a new volume on macOS that *is* case sensitive:

- Open Disk Utility (:file:`/Applications/Utilities/Disk Utility`)
- Select your APFS container in the sidebar
- Click + (*Add Volume*)
- Set the format to *APFS (Case-sensitive)*
- Name it (e.g., ``devel``) and click Add
- The new volume mounts at :file:`/Volumes/devel`

Step 2. Re-initialize Podman (every restart of Podman)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Next, we need to tell Podman about that new volume, and get it mounted in the
podman machine. The podman machine is the VM used by Podman to emulate Linux --
it's sort of the parent container of the normal containers we use. We do this
by re-making the podman machine, including its default mounts but also our new
one (you'll need to change your volume name to the one you created above):

.. warning::

   :cmd:`podman machine rm --force` deletes the Podman VM **including all pulled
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

Step 3. Install conda on the case-sensitive volume (one-time setup)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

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
  bash script with :cmd:`bash -c ...` that performs the Miniforge installation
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

Step 4. Create environments (as needed)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Now that conda is installed, for conda env creation and maintenance you can use
the following:

.. code-block:: bash

   # launch a shell for conda maintenance
   launch.py \
     --mount ~/.devcontainer/.conda:/home/devuser/.conda \
     --mount ~/.devcontainer/.cache:/home/devuser/.cache \
     --mount /Volumes/devel \
     --path-prepend /Volumes/devel/miniforge/bin \
     shell

If you're working in a project directory on the regular macOS filesystem and
want a case-sensitive env you can let an agent use:

.. code-block:: bash

   # single command for creating an env
   launch.py \
     --mount ~/.devcontainer/.conda:/home/devuser/.conda \
     --mount ~/.devcontainer/.cache:/home/devuser/.cache \
     --mount /Volumes/devel \
     --path-prepend /Volumes/devel/miniforge/bin \
     shell conda create -p /Volumes/devel/proj-env --file requirements.txt


Step 5. Use environments (routine usage)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Now whenever you run an agent, provide that path to ``--conda-env``. In this
example for testing, we're running :cmd:`codex exec` to just run that prompt
and then exit, but running the agent as normal will allow it to use that conda
env.

.. code-block:: bash

   # routine usage
   launch.py \
     --conda-env /Volumes/devel/proj-env \
     codex exec "what version of pandas do I have installed, and what directory is it in?"
