.. _tutorial-bedrock-agent:

Run an agent on Amazon Bedrock
==============================

In this tutorial you will run Claude Code, Pi or OMP in a Podman container,
using models hosted on Amazon Bedrock and authenticated with AWS SSO.

`Pi <https://github.com/earendil-works/pi/tree/main/packages/coding-agent>`__
is a minimal, model-agnostic harness. `OMP <https://github.com/can1357/oh-my-pi>`__
(Oh My Pi) is also model-agnostic, with many more built-in features. Claude
Code is tied to Anthropic models.

Before you start
----------------

- You have completed :ref:`startcodex`, so Podman, :file:`launch.py` and
  :file:`refresh.py` work on your local machine.
- AWS SSO works on your local machine: :cmd:`aws sso login` succeeds, and
  :cmd:`aws sts get-caller-identity` prints your account. If not, follow
  :ref:`set-up-aws-sso` first. (:nih:`NIH-specific`: At NIH this includes
  a one-time ServiceNow request that can take several days).

You do **not** need a native install of the agent like with Codex. AWS SSO
replaces the native login that Codex needed.

Step 1. Export environment variables
------------------------------------

Add these to :file:`~/.bashrc` (or your shell's equivalent), then open a new
terminal:

.. tab-set::

   .. tab-item:: Claude Code
      :sync: agent-claude

      .. code-block:: bash

         export CLAUDE_CODE_USE_BEDROCK=1  # Tells Claude to expect Bedrock
         export CLAUDE_CODE_NO_FLICKER=1   # Flicker-free fullscreen rendering
         export AWS_REGION=us-east-1       # Already set during SSO setup

   .. tab-item:: Pi
      :sync: agent-pi

      .. code-block:: bash

         export PI_USE_BEDROCK=1
         export AWS_REGION=us-east-1       # Already set during SSO setup

   .. tab-item:: OMP
      :sync: agent-omp

      .. code-block:: bash

         export OMP_USE_BEDROCK=1
         export AWS_REGION=us-east-1       # Already set during SSO setup

.. tip::

   You know it worked when :cmd:`echo $CLAUDE_CODE_USE_BEDROCK` (or
   ``$PI_USE_BEDROCK`` / ``$OMP_USE_BEDROCK``) prints ``1``.

Step 2. Refresh credentials
---------------------------

.. code-block:: bash

   refresh.py

This logs in with AWS SSO if needed and exports short-lived credentials for the
container to use.

.. tip::

   You know it worked when :cmd:`ls ~/.aws/llm-export/` lists ``config`` and
   :file:`credentials.json`.

Step 3. Launch the agent
------------------------

Go to the practice directory from the first tutorial and launch:

.. tab-set::

   .. tab-item:: Claude Code
      :sync: agent-claude

      .. code-block:: bash

         cd ~/agent-tutorial
         launch.py claude

      Claude Code prompts you to choose a color scheme and to allow
      permissions in the directory.

   .. tab-item:: Pi
      :sync: agent-pi

      .. code-block:: bash

         cd ~/agent-tutorial
         launch.py pi

      Use :cmd:`/model` to choose a model. :nih:`NIH-specific` Bedrock model
      names must start with ``us.``.

   .. tab-item:: OMP
      :sync: agent-omp

      .. code-block:: bash

         cd ~/agent-tutorial
         launch.py omp

      Use :cmd:`/model` to choose a model. :nih:`NIH-specific` Bedrock model
      names must start with ``us.``.

Ask ``what's in README.md?``.

.. tip::

   You know it's working when the model answers that the file contains
   "hello".

What happened? See :ref:`aws-credential-flow` for how the credentials reach the
container, and :ref:`credentials-and-mounts` for exactly what was mounted.

Next steps
----------

- Run it on a remote host: :ref:`run-on-remote-host`
- When credentials expire: :ref:`refresh-credentials`
- Configure your agent: :ref:`config-claude`, :ref:`config-pi`,
  :ref:`config-omp`
- Other ways of calling :cmd:`launch.py`: :ref:`launch`
- How containers work here: :ref:`containers`
- Working with agents in general: :ref:`tips`

Official documentation
~~~~~~~~~~~~~~~~~~~~~~

.. tab-set::

   .. tab-item:: Claude Code
      :sync: agent-claude

      - `How Claude Code works <https://code.claude.com/docs/en/how-claude-code-works>`__
      - `Understanding the context window <https://code.claude.com/docs/en/context-window>`__
      - `Common workflows <https://code.claude.com/docs/en/common-workflows>`__
      - `Explore the .claude directory <https://code.claude.com/docs/en/claude-directory>`__

   .. tab-item:: Pi
      :sync: agent-pi

      - `Pi coding agent README <https://github.com/earendil-works/pi/tree/main/packages/coding-agent>`__
      - `Pi settings <https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/settings.md>`__

   .. tab-item:: OMP
      :sync: agent-omp

      - `OMP README <https://github.com/can1357/oh-my-pi>`__
      - `OMP settings <https://github.com/can1357/oh-my-pi/blob/main/docs/settings.md>`__
      - `OMP providers <https://github.com/can1357/oh-my-pi/blob/main/docs/providers.md>`__
      - `OMP model configuration <https://github.com/can1357/oh-my-pi/blob/main/docs/models.md>`__
