.. _tutorial-remote-host:

Run Codex on a remote host
==========================

In this tutorial you will push your Codex login to a remote system and run
Codex there in a Singularity container. This example uses NIH's Biowulf; use
your own hostname as appropriate.

Before you start
----------------

- You have completed :ref:`startcodex`, so Codex works natively and in Podman
  on your local machine.
- You can ``ssh`` to the remote host.

Step 1. Push your credentials
-----------------------------

On your *local* machine, run (using your own host name):

.. code-block:: bash

   refresh.py --kind codex --remote biowulf.nih.gov

(If you don't have :file:`refresh.py` yet, see :ref:`getscripts`.)

Step 2. Prepare the remote
--------------------------

Log in to the remote system. On Biowulf, get an interactive node and load the
Singularity module:

.. code-block:: bash

   ssh biowulf.nih.gov      # log in
   sinteractive             # allocate interactive node
   module load singularity  # make Singularity available

Download :file:`launch.py` to the remote. This puts it in your home directory
and makes it executable:

.. code-block:: bash

   curl -fSsL -o ~/launch.py https://raw.githubusercontent.com/nichd-bspc/llm/main/launch.py
   chmod +x ~/launch.py

Step 3. Run Codex
-----------------

.. code-block:: bash

   ~/launch.py codex

Submit a prompt like "testing" to confirm that the model responds.

.. tip::

   You know it works when :cmd:`launch.py codex` on the *remote* system, using
   Singularity, behaves like the native and Podman versions you ran locally.

What happened? See :ref:`login-remote-transfer`.

Next steps
----------

- Use another agent on the remote: :ref:`run-on-remote-host`
- Keep credentials fresh: :ref:`refresh-credentials`
- Put :file:`launch.py` on your ``PATH``: :ref:`getscripts`
