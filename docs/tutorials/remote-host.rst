.. _tutorial-remote-host:

Run Codex on a remote host
==========================

In this tutorial you will push your Codex login to a remote system and run
Codex there in a Singularity container.

The steps that prepare the remote are written for :nih:`NIH-specific` NIH's
Biowulf cluster. On another HPC system, everything else is the same; see
:ref:`run-on-remote-host` for how to get Singularity there.

Before you start
----------------

- You have completed :ref:`startcodex`, so Codex works natively and in Podman
  on your local machine, and :file:`refresh.py` is on your ``PATH``.
- You can :cmd:`ssh` to the remote host.

In your *local* terminal, set the host name once. The commands below use it:

.. code-block:: bash

   # Set this to be whatever your remote is
   HOST=biowulf.nih.gov

Step 1. Push your credentials
-----------------------------

On your *local* machine, run:

.. code-block:: bash

   refresh.py --kind codex --remote $HOST

Then check that the file arrived:

.. code-block:: bash

   ssh $HOST 'ls ~/.codex/auth.json'

.. tip::

   You know it worked when the last command prints the path rather than
   ``No such file or directory``.

Step 2. Prepare the remote
--------------------------

Log in to the remote system, get an interactive node if needed, and load the Singularity
module:

.. code-block:: bash

   ssh $HOST                # log in
   sinteractive             # allocate interactive node
   module load singularity  # make Singularity available
   singularity --version


Ensure that :file:`launch.py` is on the path *on the remote system*, see :ref:`getscripts`.

.. tip::

   You know it worked when :cmd:`singularity --version` prints a version and
   :cmd:`~/launch.py -h` prints the help.

Step 3. Run Codex
-----------------

Still on the remote, go to a directory to practice in, and start Codex:

.. code-block:: bash

   mkdir -p ~/agent-tutorial
   cd ~/agent-tutorial
   echo hello > README.md
   ~/launch.py codex

The first run downloads the Singularity image, which can take several
minutes. Later runs reuse it.

Ask ``what's in README.md?``. The model should answer that it contains
"hello".

.. tip::

   You know it works when :cmd:`~/launch.py codex` on the *remote* system,
   using Singularity, behaves like the native and Podman versions you ran
   locally.

What happened? See :ref:`login-remote-transfer`.

Next steps
----------

- Over time, the Singularity/Aptainer cache may fill up. See
  :ref:`singularity-caching` for ways of handling this.
- Use another agent on the remote: :ref:`run-on-remote-host`
- Keep credentials fresh: :ref:`refresh-credentials`
- Put :file:`launch.py` on your ``PATH``: :ref:`getscripts`
