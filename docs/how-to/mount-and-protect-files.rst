.. _mount-and-protect-files:

Mount and protect files
=======================

Choose what the container can see. For the defaults, see
:ref:`credentials-and-mounts`; for conda environments, see
:ref:`conda-only-linux`.

Let the container see something outside the working directory:

.. code-block:: bash

   launch.py --mount /data/experiment1 codex

Mount a directory read-only inside the container:

.. code-block:: bash

   launch.py --mount /data/experiment1:/data/experiment1:ro codex

Mount the current working directory as read-only, so the agent can read but not
modify your files:

.. code-block:: bash

   launch.py --global-read-only codex

Keep the working directory writable but protect a single subdirectory. The
``--ro`` path is re-mounted read-only on top of the read-write workspace, so its
contents remain readable but cannot be modified:

.. code-block:: bash

   launch.py --ro data codex

``--ro`` takes a path relative to the current working directory (or an absolute
path inside it) and may be repeated to protect several subdirectories.

Hide a sensitive subdirectory of the working directory from the container. The
rest of the working directory is mounted as usual, but the masked path is
shadowed by an empty, read-only directory so its contents are not visible
inside the container:

.. code-block:: bash

   launch.py --mask secrets codex

``--mask`` takes a path relative to the current working directory (or an
absolute path inside it) and may be repeated to mask several subdirectories.

To keep a default set of extra mounts, put them in
``LLM_DEVCONTAINER_MOUNTS`` as a shell-style (space-separated) list:

.. code-block:: bash

   export LLM_DEVCONTAINER_MOUNTS="$HOME/data /scratch/shared:/scratch/shared:ro"

   # equivalent of the following, but will happen by default:
   # launch.py --mount $HOME/data --mount /scratch/shared:/scratch/shared:ro
