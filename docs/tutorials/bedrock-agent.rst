.. _tutorial-bedrock-agent:

Run an agent on Amazon Bedrock
==============================

In this tutorial you will run Claude Code, Pi or OMP in a Podman container,
using models hosted on Amazon Bedrock and authenticated with AWS SSO. Pick the
tab for the agent you want; each step works the same way for all three.

`Pi <https://github.com/earendil-works/pi/tree/main/packages/coding-agent>`__
is a minimal, model-agnostic harness. `OMP <https://github.com/can1357/oh-my-pi>`__
(Oh My Pi) is also model-agnostic, with many more built-in features. Claude
Code is tied to Anthropic models.

Before you start
----------------

- You have completed :ref:`startcodex`, so Podman and :file:`launch.py` work
  on your local machine, and :file:`refresh.py` is on your ``PATH``.
- :nih:`NIH-specific` You have an AWS STRIDES account; see `STRIDES enrollment
  <https://cloud.nih.gov/enrollment/>`__.

You do **not** need a native install of the agent: AWS SSO replaces the native
login that Codex needed.

Step 1. Set up AWS SSO
----------------------

Follow :ref:`set-up-aws-sso`. This is done once, and includes provisioning your
group, installing AWS CLI v2 and authenticating.

.. tip::

   You are done when :cmd:`aws sso login` opens the browser and you get the
   confirmation page, and :cmd:`echo $AWS_PROFILE` prints your SSO profile on
   your local machine. (Leave it unset on remote hosts; see
   :ref:`env-aws-profile`.)

Step 2. Export environment variables
------------------------------------

Add these to :file:`~/.bashrc` (or your shell's equivalent), then open a new
terminal:

.. tab-set::

   .. tab-item:: Claude Code
      :sync: agent-claude

      .. code-block:: bash

         export CLAUDE_CODE_USE_BEDROCK=1  # Tells Claude to expect Bedrock
         export CLAUDE_CODE_NO_FLICKER=1   # Improves interface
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

Step 3. Refresh credentials
---------------------------

.. code-block:: bash

   refresh.py

This logs in with AWS SSO if needed and exports short-lived credentials for the
container to use.

Step 4. Launch the agent
------------------------

In a directory you are comfortable giving the agent access to:

.. tab-set::

   .. tab-item:: Claude Code
      :sync: agent-claude

      .. code-block:: bash

         launch.py claude

      Claude Code prompts you to choose a color scheme and to allow
      permissions in the directory.

   .. tab-item:: Pi
      :sync: agent-pi

      .. code-block:: bash

         launch.py pi

      Use :cmd:`/model` to choose a model. :nih:`NIH-specific` Bedrock model
      names must start with ``us.``.

   .. tab-item:: OMP
      :sync: agent-omp

      .. code-block:: bash

         launch.py omp

      Use :cmd:`/model` to choose a model. :nih:`NIH-specific` Bedrock model
      names must start with ``us.``.

Submit a prompt like "testing" to confirm that the model responds.

.. tip::

   You know it's working when you send a prompt and get a response from the
   model.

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

**From official Claude docs:**

- `How Claude Code works <https://code.claude.com/docs/en/how-claude-code-works>`__
- `Understanding the context window <https://code.claude.com/docs/en/context-window>`__
- `Common workflows <https://code.claude.com/docs/en/common-workflows>`__
- `Explore the .claude directory <https://code.claude.com/docs/en/claude-directory>`__
