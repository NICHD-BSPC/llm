.. _run-on-remote-host:

Run an agent on a remote host
=============================

Run any harness (:cmd:`codex`, :cmd:`claude`, :cmd:`pi` or :cmd:`omp`) in
a Singularity container on a remote HPC system. You should already have it
working locally; see :ref:`tutorial-remote-host` for a first walkthrough. The
examples use :nih:`NIH-specific` Biowulf (``biowulf.nih.gov``); substitute your
own host. Singularity is `already available on Biowulf
<https://hpc.nih.gov/apps/singularity.html>`__.

1. **Push credentials** from your *local* machine:

   .. code-block:: bash

      refresh.py --remote biowulf.nih.gov

   Add ``--kind codex`` to push only Codex credentials. For Bedrock agents this
   exports the managed AWS bundle to :file:`~/.aws/llm-export` on the remote;
   the local SSO cache is not transferred. See :ref:`refresh` for options.

2. **Log in to the remote.** On Biowulf, get an interactive node and load
   Singularity:

   .. code-block:: bash

      ssh biowulf.nih.gov
      sinteractive
      module load singularity

3. **Get** :file:`launch.py` **on the remote** if it isn't there already; see
   :ref:`getscripts`. This one-liner puts it in your home directory:

   .. code-block:: bash

      curl -fSsL -o ~/launch.py https://raw.githubusercontent.com/nichd-bspc/llm/main/launch.py
      chmod +x ~/launch.py

4. **Launch:**

   .. code-block:: bash

      launch.py codex   # or claude, pi, omp

Notes
-----

- Environment variables exported in your *local* shell startup file are not
  available on the remote. Add the ones the agent needs (for example
  ``CLAUDE_CODE_USE_BEDROCK``, ``AWS_REGION``) to the remote's
  :file:`~/.bashrc`. Leave ``AWS_PROFILE`` unset there; see
  :ref:`env-aws-profile`.
- Bedrock credentials expire hourly. Push fresh ones with
  :ref:`refresh-remote-sessions`.
- If something goes wrong, see :ref:`ts-remote` and :ref:`ts-singularity`.
