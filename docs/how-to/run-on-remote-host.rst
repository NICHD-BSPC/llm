.. _run-on-remote-host:

Run an agent on a remote host
=============================

Run any harness (:cmd:`codex`, :cmd:`claude`, :cmd:`pi` or :cmd:`omp`) in
a Singularity container on a remote Linux host such as an HPC cluster. You
should already have it working locally; see :ref:`tutorial-remote-host` for
a first walkthrough. In the examples, ``HOST`` is the remote host, for example
:nih:`NIH-specific` ``biowulf.nih.gov`` (Singularity is `already available on
Biowulf <https://hpc.nih.gov/apps/singularity.html>`__).

1. **Push credentials** from your *local* machine:

   .. code-block:: bash

      refresh.py --remote HOST

   If your username on the remote differs from your local one, add ``--user
   USERNAME``. Add ``--kind codex`` to push only Codex credentials. For Bedrock
   agents this exports the managed AWS bundle to :file:`~/.aws/llm-export` on
   the remote; the local SSO cache is not transferred. See
   :ref:`refresh-kind` for what each kind pushes.

2. **Log in to the remote and make Singularity available.**

   .. tab-set::

      .. tab-item:: :nih:`NIH-specific` Biowulf (NIH)

         Get an interactive node and load the module:

         .. code-block:: bash

            ssh HOST
            sinteractive
            module load singularity

      .. tab-item:: Other hosts

         .. code-block:: bash

            ssh HOST
            singularity --version

         If ``singularity`` is not found, check your site's documentation; it
         may be a module with a different name, or only available on compute
         nodes. :cmd:`launch.py` calls the ``singularity`` command, so on
         a host that has only Apptainer, check that ``singularity`` is
         available as a compatibility alias (Apptainer installs usually
         provide it).

3. **Get** :file:`launch.py` **on the remote** if it isn't there already. See :ref:`getscripts`.

4. **Set the agent's environment variables on the remote.** Variables exported
   in your *local* shell startup file are not available on the remote. Add the
   ones your agent needs to the remote's :file:`~/.bashrc`:

   .. list-table::
      :header-rows: 1

      * - Agent
        - Remote variables
      * - Codex
        - none
      * - Claude Code
        - ``CLAUDE_CODE_USE_BEDROCK=1``, ``AWS_REGION``
      * - Pi on Bedrock
        - ``PI_USE_BEDROCK=1``, ``AWS_REGION``
      * - OMP on Bedrock
        - ``OMP_USE_BEDROCK=1``, ``AWS_REGION``

   Add ``LLM_DEVCONTAINER_CERTS`` too if the remote's network needs it (see
   :ref:`enterprise-certificates`). Leave ``AWS_PROFILE`` unset on the remote;
   see :ref:`env-aws-profile`.

5. **Launch:**

   .. code-block:: bash

      launch.py codex   # or claude, pi, omp

   The first launch pulls the SIF image, which can take several minutes.


.. _singularity-caching:

Caching
-------

- The default image is an ``oras://`` URI, so Singularity downloads it into its
  own cache (by default :file:`~/.singularity/cache`, or
  :file:`~/.apptainer/cache` for Apptainer) and reuses it until the tag moves.
- If your home directory has a small quota, point ``SINGULARITY_CACHEDIR`` (or
  ``APPTAINER_CACHEDIR``) at a larger directory. 
- To use a fixed local file instead, see :ref:`choose-image-version`.
- You can also keep the cache in the default location and periodically run
  :cmd:`singularity cache clean`.

