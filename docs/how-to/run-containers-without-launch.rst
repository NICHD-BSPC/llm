.. _run-containers-without-launch:

Run containers without :cmd:`launch.py`
=======================================

You can use the containers outside the context of :ref:`launch` to get a bash
shell, from which you can start one of the agents.

With Podman (or Docker), only what you mount is visible:

.. code-block:: bash

   podman run --rm -it ghcr.io/nichd-bspc/llm

With Singularity, always add ``--no-home --cleanenv``. Without them
Singularity **mounts your entire home directory** and **exposes all of your
environment variables** to the container:

.. code-block:: bash

   singularity exec --no-home --cleanenv oras://ghcr.io/nichd-bspc/llm-sif:latest bash

Both examples use the overall ``latest`` image; see :ref:`image-tags` for the
per-harness tags.

.. warning::

   Neither command mounts any credentials, so the agents won't be logged in.

   Consider using the output of :cmd:`launch.py --dry-run shell` as a starting
   point for composing your own commands, since that shows all of the mounts
   and environment variable exports needed.
