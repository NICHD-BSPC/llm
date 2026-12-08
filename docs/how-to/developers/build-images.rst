.. _build-images:

Build and test images locally
=============================

Use this when you want a customized image, or want to test changes to the
:file:`Dockerfile`. The published images are built by CI (see
:ref:`images-created`), so you don't need this just to use the tools.

You need Podman Desktop installed and running, and a working
:cmd:`launch.py codex` from a published image.

Build the Podman image
----------------------

The :file:`Dockerfile` is the specification, so that is the usual place to
customize. Build once, then rebuild whenever you want updated tooling:

.. code-block:: bash

   ./build.py

To pin a tool or force a fresh build:

.. code-block:: bash

   ./build.py --codex-version 0.125.0
   ./build.py --no-cache

See :ref:`build` for all options.

If your network uses TLS interception, the first build may fail because the
container does not yet trust the enterprise certificates. Download a PEM
bundle (see :ref:`enterprise-certificates`) and pass it explicitly;
:cmd:`build.py` does not read ``LLM_DEVCONTAINER_CERTS``:

.. code-block:: bash

   ./build.py --certs ~/certs.pem

Container sessions run as a non-root user without ``sudo``, and there is no
option to change that. To add system packages, install them in the
:file:`Dockerfile` (or a derived image, as root) and switch back to the
non-root user.

Test the image
--------------

.. code-block:: bash

   refresh.py
   launch.py --image-name llm-devcontainer codex

This mounts the current directory and starts Codex. Run a ``!``-prefixed shell
command such as ``! ls ~`` to check that other host directories are not
mounted. If you built with ``--arch``, pass the same value to
:cmd:`launch.py`. See :ref:`launch` for all options.

Resolve tool versions manually
------------------------------

CI does this once per run with :file:`.ci/tool_versions.py`; see
:ref:`ci-version-pinning`. To produce the same manifest yourself (Python
standard library only):

.. code-block:: bash

   python3 .ci/tool_versions.py --output tool-versions.json

Convert to a Singularity image
------------------------------

Create a tarball of the Podman image:

.. code-block:: bash

   podman save -o llm-image.tar --format docker-archive llm-devcontainer

Transport it to a machine with Singularity installed:

.. code-block:: bash

   rsync -arv --progress llm-image.tar user@hostname:/path/on/remote/llm-image.tar

On that machine, convert it to SIF:

.. code-block:: bash

   singularity build llm.sif docker-archive:/path/on/remote/llm-image.tar

Then run it with an absolute path (relative ``--sif-path`` values resolve
against :file:`launch.py`'s directory, not the current directory):

.. code-block:: bash

   launch.py --sif-path $PWD/llm.sif codex
