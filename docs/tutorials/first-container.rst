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

- A Mac with `Podman Desktop <https://podman-desktop.io/>`__ installed. (Only
  tested on a Mac. Why Podman? See :ref:`container-runtimes`.)
- The scripts from this repo, :file:`launch.py` and :file:`refresh.py`, on your
  ``PATH``; see :ref:`getscripts`. Check with:

  .. code-block:: bash

     launch.py -h
     refresh.py -h

Step 1. Log in to Codex natively
--------------------------------

First confirm that the Codex CLI works directly on your machine, without
a container. Even if you only plan to use Codex in a container, you need this
native copy because :ref:`refresh` uses it to log in.

1. Install the `Codex CLI <https://developers.openai.com/codex/cli>`__:

   .. code-block:: bash

      curl -fsSL https://chatgpt.com/codex/install.sh | sh

2. Make a practice directory with one file in it, and go there:

   .. code-block:: bash

      mkdir ~/agent-tutorial
      cd ~/agent-tutorial
      echo hello > README.md

3. Run :cmd:`codex` from the terminal.
4. When Codex starts, select the first login option, *Sign in with ChatGPT*.
   A web browser opens for single sign-on.
5. After login, Codex detects it automatically. Allow permission to work in the
   current directory.
6. Type the prompt ``what's in README.md?``. The model should answer that it
   contains "hello".
7. Press Ctrl-C twice, or type :cmd:`/exit`, to quit.

.. tip::

   You know it worked when you start :cmd:`codex` again, it does not ask you to
   log in, and a prompt gets a response.

What happened? See :ref:`login-codex-auth-json`.

Step 2. Run Codex in a Podman container
---------------------------------------

Running Codex natively can still allow read access to your entire computer
unless configured carefully. In a container however, the model sees *only* the
directory you start it from. (See :ref:`why-containers` for the reasoning.)

1. Make sure Podman is running:

   .. code-block:: bash

      podman info

   If this prints a connection error, start Podman Desktop (or run
   :cmd:`podman machine start`) and try again. The Podman machine should be
   rootless; if :cmd:`launch.py` warns about rootful mode, see
   :ref:`ts-podman-rootful`.

2. In :file:`~/agent-tutorial`, run the following. The first time it takes
   a minute or so to download and prepare the container:

   .. code-block:: bash

      cd ~/agent-tutorial
      launch.py codex

3. Ask ``what's in README.md?`` again. The answer should be the same as
   before.
4. Now ask ``list the files in my home directory``. Inside the container, the
   home directory is :file:`/home/devuser`, and your own files are not there:
   only :file:`~/agent-tutorial` (and Codex's own config) was mounted.
5. Press Ctrl-C twice, or type :cmd:`/exit`, to quit.

.. tip::

   You know it worked when :cmd:`launch.py codex` answers about
   :file:`README.md` like the native installation in step 1, but cannot see
   the rest of your home directory.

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

Official documentation
~~~~~~~~~~~~~~~~~~~~~~

- `Best practices <https://developers.openai.com/codex/learn/best-practices>`__
- `Features <https://developers.openai.com/codex/cli/features>`__
- `Slash commands <https://developers.openai.com/codex/cli/slash-commands>`__
