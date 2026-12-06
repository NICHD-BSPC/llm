.. _startcodex:

Getting started: Codex
======================

.. note::

   :nih:`NIH-specific` At NIH, it is more straightforward to get up and running
   with Codex. This is due to how login works. So this section will walk you
   through a progression of setting up Codex locally on your Mac laptop, then
   running it locally in a Podman container, then running it on a remote system
   in a Singularity container.

   Later, once Codex is up and running, you can explore using AWS Bedrock with
   Claude Code or Pi harnesses.

Step 1. Codex locally ("native" installation)
---------------------------------------------

The minimal first step is to confirm that the Codex CLI works locally, without
a container. This is the so-called "native" installation. Even if you are planning on
only calling models from Codex inside a container, this native version still
needs to be set up because we need to use it when refreshing login credentials.

1. Install `Codex CLI <https://developers.openai.com/codex/cli>`__ on your local machine.
2. Navigate to a directory you are comfortable letting Codex see (not your home directory!)
3. Run :cmd:`codex` from the terminal.
4. When Codex starts, select the first login option, *Sign in with ChatGPT*.
   A web browser will open for single sign-on.
5. After successful login, the running Codex instance detects the login
   automatically. Allow permission to work in the current directory.
6. Type in a prompt (even just the word "testing"). It's working if the model
   responds.
7. Ctrl-C twice, or :cmd:`/exit` to quit.
8. Start Codex again. This time you should not need to log in, and submitting
   a test prompt should again work.

.. tip::

   You know it worked when you can start Codex from the command line without
   needing to log in again, send a prompt, and get a response.

.. details:: What did this do?

   Choosing "Sign in with ChatGPT" opened your web browser to a specific
   website. Logging in through the website triggered a redirect back to your
   computer, which the listening Codex saw. It took the payload from that
   redirect and created (or updated) the file :file:`~/.codex/auth.json`.

   This file contains your credentials. We will be transporting this file into
   containers and to the remote host to authenticate in Codex instances running
   there. Treat this file like a password because it allows Codex to
   authenticate as you. See `official Codex documentation on auth.json
   <https://developers.openai.com/codex/auth#fallback-authenticate-locally-and-copy-your-auth-cache>`__
   for more.

Step 2. Codex locally (podman container)
----------------------------------------

Running Codex natively as above still can allow read access to your entire
computer. While updates to Codex are improving the sandboxing, running in
a container helps isolate further by only mounting what is needed into the
container. That is, we create a so-called "allow list" of what the model can
see. By default, this is *only* the working directory from which you start the
container.

Since we are using the container as our isolation mechanism, we can then run
Codex with more permissive settings when inside the container (in fact, the
Codex sandbox doesn't work inside a container).

After confirming you have a local native instance of Codex working as described
above, do the following:

1. Install `Podman Desktop <https://podman-desktop.io/>`__ and ensure it is running. **NOTE: only tested on a Mac.**
2. Download the :file:`launch.py` script from this repo (see :ref:`getscripts`
   for details on this).
3. Navigate to a directory you are comfortable letting Codex see
4. Run the following; it may take a few seconds the first time because it needs
   to download and prepare the container:

   .. code-block:: bash

      launch.py codex

5. Similar to above, submit a prompt to confirm that the model replies.
6. Ctrl-C twice, or :cmd:`/exit` to quit.

.. tip::

   You know it worked when you can run :cmd:`launch.py codex` and it behaves
   similarly to the native installation in the first section, except this time
   it was through a Podman container.

.. details:: What did this do?

   - :cmd:`launch.py` detected you're running on a Mac and that Podman is the
     appropriate container runtime.
   - Podman downloaded the image that was previously created and hosted by this
     repo, which already has Codex installed
   - Podman started up the image to create a container
   - During this creation process, we automatically mounted the current working
     directory into the container (the launcher does this by default)
   - We also automatically mounted your :file:`~/.codex` directory (which
     contains :file:`auth.json`) into the container so that the isolated Codex
     instance in the container could log in (also done by the launch script).
     This is how the instance of Codex running inside the container knows it's
     you.
   - We started Codex in the running container. Codex was
     started with the ``--sandbox danger-full-access`` argument, effectively
     disabling Codex's sandbox because we are using the container for isolation.
   - Exiting Codex automatically exited the container.

.. details:: Codex daemon

   Codex runs agent sessions in a background ``codex app-server`` daemon. For
   ``launch.py codex`` and ``launch.py shell``, each container gets its own
   daemon, which runs the image's own Codex build. The launcher does this by
   overlaying the daemon's directories in :file:`~/.codex` (which daemon build
   to run, process IDs, and control sockets) with temporary per-container
   directories. This avoids Codex trying to use the host's version of the
   daemon or trying to re-install it on every single launch, but still allows
   the daemon to be available within the container, including for ``codex
   agents``. Separate containers have separate daemons. The temporary
   directories are removed when the launcher exits.

.. warning::

   If you are on VPN, or otherwise on a network that is intercepting your
   SSL/TLS traffic, you may get connection errors inside the container. See
   :ref:`enterprise-certificates` for how to fix this.

   It involves downloading your enterprise certificate bundle and passing it to
   :cmd:`launch.py` with ``--certs`` or ``LLM_DEVCONTAINER_CERTS``.

   For other connection issues, see :ref:`troubleshooting`.


Step 3. Remote Codex (Singularity)
----------------------------------

Next, we'll run Codex on a remote system (like NIH's Biowulf HPC).

1. Download the :file:`refresh.py` script from this repo locally; it is most
   convenient to put it on your PATH. As above, see :ref:`getscripts` for more
   info on this.

2. Run it like this; in this example we're using NIH's Biowulf as the hostname
   and connecting as our current username; modify as appropriate for your
   situation:

   .. code-block:: bash

      refresh.py --kind codex --remote biowulf.nih.gov

3. Log in to the remote system. If using NIH's Biowulf, get an interactive node
   and load the Singularity module:

   .. code-block:: bash

      ssh biowulf.nih.gov      # log in
      sinteractive             # allocate interactive node
      module load singularity  # make Singularity available

4. Download the :file:`launch.py` script from this repo to the remote. If you want
   a one-liner, this will put it in your home directory (:file:`~/launch.py`)
   and make it executable, but you may want to put it somewhere on your PATH
   for convenience (see :ref:`getscripts`).

   .. code-block:: bash

      curl -fSsL -o ~/launch.py https://raw.githubusercontent.com/nichd-bspc/llm/main/launch.py
      chmod +x ~/launch.py

5. Run the following, and test like you did above for the native version and
   the local container version. (If you put :file:`launch.py` on your PATH,
   you can just use :cmd:`launch.py codex`.)

   .. code-block:: bash

      ~/launch.py codex

.. tip::

   You know it works when you run :cmd:`launch.py codex` on the *remote* system
   using Singularity and it behaves similarly to the Podman and native versions
   above.

.. details:: What did this do?

   - The refresh script checked to see if you were logged in to Codex on the
     local machine. If not, it ran :cmd:`codex login` (using the native local
     installation from above) to refresh the :file:`~/.codex/auth.json` file
   - Then it used rsync to transport the local copy of :file:`~/.codex/auth.json` to the remote system
   - We need the launcher script on the other system, hence needing to download it there as well.
   - Running :cmd:`launch.py codex` on the remote machine identified that we
     were on a Linux host so that we should use Singularity. It downloaded the
     Singularity image, disabled Singularity's default behavior of mounting
     your *entire* home directory, mounted :file:`~/.codex` into the container
     (which includes the ``auth.json`` credentials), and started Codex.

Step 4. Configure Codex
-----------------------

See :ref:`config-codex` for configuration.

Step 5. Routine usage
---------------------

Periodically, your credentials stored in :file:`~/.codex/auth.json` will
expire. Use the :ref:`refresh` script to update them and push to a remote.

Each time you start the container, you will use the latest built image for the
harness you are launching: ``ghcr.io/nichd-bspc/llm:codex-latest`` for podman or
``oras://ghcr.io/nichd-bspc/llm-sif:codex-latest`` for Singularity. These
per-harness tags only move when Codex itself changes version, so you are not
pulling a fresh image every day when Codex is unchanged.

If you don't want this behavior you can use the ``--image-name`` argument to
:ref:`launch` to pin to a particular version: e.g.,
``--image-name ghcr.io/nichd-bspc/llm:codex-0.125.0``, or other tags listed on
the `images page
<https://github.com/NICHD-BSPC/llm/pkgs/container/llm/versions>`__. You can also
pass ``--tag`` to choose a tag without retyping the full image name, e.g.
``--tag latest`` to use the latest overall image, or ``--tag codex-0.125.0`` to
pin a version.

Next steps
----------

**From these docs:**

- :ref:`launch` for more advanced ways of calling :cmd:`launch.py`
- :ref:`containers` for more details on containers
- :ref:`tips` for working with agents in general

**From official Codex docs:**

- `Codex official docs: best practices <https://developers.openai.com/codex/learn/best-practices>`__
- `Codex official docs: features <https://developers.openai.com/codex/cli/features>`__
- `Codex official docs: slash commands <https://developers.openai.com/codex/cli/slash-commands>`__
