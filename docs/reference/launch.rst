.. _launch:

:cmd:`launch.py`
================

Runs the agent inside a container, assuming credentials are already available,
e.g., by running :ref:`refresh`.

- Starts :cmd:`codex`, :cmd:`claude`, :cmd:`pi`, :cmd:`omp`, or an interactive shell in a container
- Passes through mounts, env vars, cert bundles, and optional conda environments
- Detects Podman vs Singularity, or accepts an explicit backend
- Pulls the published image for the launched harness by default; see
  :ref:`image-tags` for the tags and :ref:`choose-image-version` to pick one
- By default, mounts the current working directory and only the
  credential/config paths relevant to the called tool; see
  :ref:`credentials-and-mounts`

Synopsis
--------

.. note::

   Any arguments that come **before** the tool (codex/claude/pi/omp) are interpreted as arguments for :cmd:`launch.py`.

   Any arguments that come **after** the tool are interpreted as arguments for the tool.

   For example, this shows the help for :cmd:`launch.py` (note the ``-h`` comes *before* ``codex``):

   .. code-block:: bash

      launch.py -h codex

   But this shows the help for codex, as run through the container (note the ``-h`` comes *after* ``codex``):

   .. code-block:: bash

      launch.py codex -h

Examples
--------

Unless noted otherwise, these examples use Codex. Replace ``codex`` with
``claude``, ``pi``, ``omp``, or ``shell`` as needed.

Run codex, detecting container runtime automatically (Podman on Mac, Singularity
on Linux):

.. code-block:: bash

   launch.py codex

Run a shell for debugging -- this will mount credentials for all supported
agents:

.. code-block:: bash

   launch.py shell

Resume a session:

.. code-block:: bash

   launch.py codex --resume 019dd08c-a96f-7090-8708-8a4f4cfa8834

One-shot prompt with an attached image and then exit:

.. code-block:: bash

   launch.py codex exec \
     -i ./image.png \
     -o out.json \
     -- \
     "extract the text from this image and return as JSON"

Options
-------

Options by topic (the generated list below is the complete one):

Mounts
   ``--mount``, ``--ro``, ``--mask``, ``--global-read-only``, ``--conda-env``,
   ``--path-prepend``, ``--workspace-mount``, ``--no-site-policy``. See
   :ref:`mount-and-protect-files` and :ref:`site-policy`.

Image
   ``--tag``, ``--image-name``, ``--sif-path``, ``--pull``, ``--arch``. See
   :ref:`choose-image-version`.

Certificates
   ``--certs`` (or ``LLM_DEVCONTAINER_CERTS``). See
   :ref:`enterprise-certificates`.

Environment
   ``--env NAME=VALUE`` (repeatable); see :ref:`launch-sensitive-values`.

Backend
   ``--backend podman|singularity`` (default: Podman on macOS, Singularity
   otherwise). Docker is not supported; see :ref:`container-runtimes`.
   Singularity-only: ``--allow-host-binds``, ``--no-site-binds``; see
   :ref:`launch-singularity-flags`.

Debugging
   ``--dry-run`` prints the composed container command and exits without
   running it (see :ref:`ts-dry-run`). With Singularity, if any host bind
   variables would be removed, the printed command starts with :cmd:`env -u VAR`
   for each, so it can be copied and run exactly as :file:`launch.py` would
   run it:

   .. code-block:: console

      $ SINGULARITY_BINDPATH=/data launch.py --dry-run codex
      WARNING: Ignoring host bind variables SINGULARITY_BINDPATH; ...
      env -u SINGULARITY_BINDPATH singularity exec ... --no-mount hostfs,cwd ...

   ``--verbose`` also reports which credential paths were found and mounted.

.. sphinx_argparse_cli::
   :module: launch
   :func: build_parser
   :prog: launch.py
   :title: Full list
   :no_default_values:

.. _launch-env-option:

Environment variables passed with ``--env``
-------------------------------------------

Provide additional environment variables to the container, or override what's
in the environment:

.. code-block:: bash

   launch.py \
     --env OMP_NUM_THREADS=1 \
     --env TZ=UTC \
     codex

Values given with ``--env`` override both the launcher's defaults (see
:ref:`launchenv`) and variables inherited from the host.

.. _launch-sensitive-values:

Sensitive values
----------------

AWS access keys, secret keys, session/security tokens, Bedrock bearer tokens,
the Codex OAuth token, any other variable whose name contains a ``KEY``,
``TOKEN``, ``SECRET``, or ``PASSWORD`` segment (for example
``ANTHROPIC_API_KEY`` or ``CLAUDE_CODE_OAUTH_TOKEN``), and proxy URLs that
contain credentials (``user:pass@``) are passed to both supported container
runtimes through a temporary environment
file rather than as command arguments. The file and its private temporary
directory are removed after the container exits or if launch fails. Sensitive
values are not shown by ``--dry-run``; only the temporary file path appears.
Newlines, NUL bytes, and quote characters are rejected in these values because
they cannot be represented consistently in both runtimes' environment-file
formats.

.. _launch-singularity-flags:

Singularity isolation flags
---------------------------

By default, admin-configured bind paths are allowed and other implicit mounts
are restricted. Specifically:

- ``--contain`` stops the host home directory and :file:`/tmp` from being
  mounted.

- ``--no-mount hostfs,cwd`` disables:

  - ``hostfs``: every host filesystem, if the site config sets ``mount hostfs = yes``
  - ``cwd``: the implicit current-directory mount (it's already mounted
    explicitly by :file:`launch.py`)

  Admin ``bind path`` entries in
  :file:`singularity.conf`/:file:`apptainer.conf` remain enabled by default
  (for example, :file:`/etc/hosts` may be required for a container to function
  correctly and so would be set here by the site admin).

- ``--cleanenv`` stops the host environment from being copied into the
  container.

- ``--pid`` and ``--ipc`` give the container its own process and IPC
  namespaces, if these are configured on the system.

- ``SINGULARITY_BIND``, ``SINGULARITY_BINDPATH``, ``SINGULARITY_MOUNT`` and
  their ``APPTAINER_`` equivalents are removed from the environment that
  :cmd:`singularity` itself runs with, so they can't add mounts. A warning
  lists any that were set that were subsequently ignored.

- ``--allow-host-binds`` keeps the bind variables ``SINGULARITY_BINDPATH`` etc
  from your environment.

- ``--no-site-binds`` disables admin ``bind path`` entries for more isolation.
  Use with caution.

``--allow-host-binds`` and ``--no-site-binds`` are independent. Neither
re-enables ``hostfs``, ``cwd``, the host home directory, or :file:`/tmp`. To
add a path, ``--mount`` is usually a better choice than ``--allow-host-binds``.

.. seealso::

   :ref:`launchenv` for the variables set inside the container.
