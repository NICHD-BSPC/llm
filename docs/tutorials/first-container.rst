.. _startcodex:

Your first agent in a container
===============================

In this tutorial you will install Codex, log in to it, and then run it inside
a Podman container on your local machine. At the end you will have a working
Codex session that can see only the directory you started it from.

.. note::

   :nih:`NIH-specific` At NIH, Codex is the most straightforward agent to get
   running, because of how its login works. Later you can try Claude Code,
   Pi or OMP using AWS Bedrock; see :ref:`tutorial-bedrock-agent`.

Before you start
----------------

- A Mac with `Podman Desktop <https://podman-desktop.io/>`__ installed and
  running. (Only tested on a Mac.)
- The scripts from this repo; see :ref:`getscripts`. For this tutorial you need
  :file:`launch.py` on your ``PATH``.

Step 1. Log in to Codex natively
--------------------------------

First confirm that the Codex CLI works directly on your machine, without
a container. Even if you only plan to use Codex in a container, you need this
native copy because :ref:`refresh` uses it to log in.

1. Install `Codex CLI <https://developers.openai.com/codex/cli>`__.
2. Navigate to a directory you are comfortable letting Codex see (not your home
   directory!).
3. Run :cmd:`codex` from the terminal.
4. When Codex starts, select the first login option, *Sign in with ChatGPT*.
   A web browser opens for single sign-on.
5. After login, Codex detects it automatically. Allow permission to work in the
   current directory.
6. Type a prompt (even just the word "testing"). The model should respond.
7. Press Ctrl-C twice, or type :cmd:`/exit`, to quit.
8. Start Codex again. This time you should not need to log in, and a test
   prompt should again work.

.. tip::

   You know it worked when you can start Codex from the command line without
   logging in again, send a prompt, and get a response.

What happened? See :ref:`login-codex-auth-json`.

Step 2. Run Codex in a Podman container
---------------------------------------

Running Codex natively can still allow read access to your entire computer. In
a container, the model sees *only* the directory you start it from. (See
:ref:`why-containers` for the reasoning.)

1. Navigate to a directory you are comfortable letting Codex see.
2. Run the following. The first time it takes a few seconds to download and
   prepare the container:

   .. code-block:: bash

      launch.py codex

3. As before, submit a prompt to confirm that the model replies.
4. Press Ctrl-C twice, or type :cmd:`/exit`, to quit.

.. tip::

   You know it worked when :cmd:`launch.py codex` behaves like the native
   installation in step 1, except that this time it ran through a Podman
   container.

What happened? See :ref:`isolation-startup`. If you get connection errors on
a VPN, see :ref:`enterprise-certificates`; for anything else, see
:ref:`troubleshooting`.

Next steps
----------

- Run Codex on a remote host: :ref:`tutorial-remote-host`
- Try an agent on Bedrock: :ref:`tutorial-bedrock-agent`
- Configure Codex: :ref:`config-codex`
- Choose a different image version: :ref:`choose-image-version`
- Other ways of calling :cmd:`launch.py`: :ref:`launch`
- Working with agents in general: :ref:`tips`

**From official Codex docs:**

- `Best practices <https://developers.openai.com/codex/learn/best-practices>`__
- `Features <https://developers.openai.com/codex/cli/features>`__
- `Slash commands <https://developers.openai.com/codex/cli/slash-commands>`__
