.. _mount-and-protect-files:

Mount and protect files
=======================

Default behavior is to allow read/write access to the directory that
:ref:`launch` was run from. This section demonstrates how to modify that
behavior.

.. seealso::

   For the defaults, see :ref:`credentials-and-mounts`.
   For mounting conda environments specifically, see :ref:`conda-only-linux`.


Add a directory
---------------

Let the container see something *outside* the working directory, you must
explicitly mount that directory:

.. code-block:: bash

   launch.py --mount /data/experiment1 codex

Mount a directory read-only inside the container:

.. code-block:: bash

   launch.py --mount /data/experiment1:/data/experiment1:ro codex

To keep a default set of extra mounts, put them in
``LLM_DEVCONTAINER_MOUNTS`` as a shell-style (space-separated) list.

.. code-block:: bash

   export LLM_DEVCONTAINER_MOUNTS="$HOME/data:$HOME/data:ro /scratch/shared"

   # equivalent of the following, but will happen by default:
   # launch.py --mount $HOME/data:$HOME/data:ro --mount /scratch/shared

For example, using this mechanism, multiple agents in separate working
directories would be able to communicate with each other via
:file:`/scratch/shared`.

Protect the working directory
-----------------------------

Mount the current working directory as read-only, so the agent can read but not
modify your files:

.. code-block:: bash

   launch.py --global-read-only codex

Keep the working directory writable but protect a *subdirectory* of the working
directory. The ``--ro`` path is re-mounted read-only on top of the read-write
workspace, so its contents remain readable but cannot be modified:

.. code-block:: bash

   launch.py --ro data codex

Hide a sensitive subdirectory of the working directory from the container. The
rest of the working directory is mounted as usual, but the masked path is
shadowed by an empty, read-only directory so its contents are not visible
inside the container:

.. code-block:: bash

   launch.py --mask secrets codex

``--ro`` and ``--mask`` take a path relative to the current working directory
(or an absolute path inside it) and may be repeated.

Work on a copy of your data
---------------------------

``--ro`` protects only the paths you name, and it is easy to miss one. When
the working directory holds data you can't easily regenerate, give the agent
a copy instead:

.. code-block:: bash

   cp -a ~/proj/analysis ~/proj/analysis-agent
   cd ~/proj/analysis-agent
   launch.py codex

When you are done, commit the changes in the copy and bring them back to the
original with git. See also :ref:`tips`.

Change where the workspace appears
----------------------------------

By default the working directory appears at the same path inside the
container. To mount it somewhere else (for example, so paths in the agent's
output don't reveal your host directory layout, or to match paths a tool
expects), give an absolute container path:

.. code-block:: bash

   launch.py --workspace-mount /work codex

The agent starts in that directory.

Note that conda environments require the same absolute path as they were
originally installed, so this will break conda environments in the working
directory. You can mount the working directory to its own independent
location and allow just the conda env to be mounted at the original absolute
path:

.. code-block:: bash

   launch.py --workspace-mount /work --conda-env env/ codex

See :ref:`conda-only-linux` for more.

Check what the container sees
-----------------------------

Print the full container command, including every mount, without running
anything:

.. code-block:: bash

   launch.py --dry-run --ro data --mask secrets codex

Or test it from a shell inside the container:

.. code-block:: bash

   launch.py --ro data --mask secrets shell

   # then, in the container
   touch data/x     # fails: Read-only file system
   ls secrets       # empty
   exit
