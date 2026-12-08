.. _choose-image-version:

Choose an image version
=======================

By default :ref:`launch` uses the per-harness ``latest`` tag (for example
``codex-latest``) from ``ghcr.io/nichd-bspc/llm``. See :ref:`image-tags` for
all tags and :ref:`images-created` for when they move.

.. note::

   If a harness version was just released and you are getting notifications
   that you should update it, you should NOT update the harnesses yourself --
   as soon as you exit the container you'll lose those changes. Images are
   built daily, so the next day's image should be updated.

Choose a published tag
----------------------

To stay on the published images but choose a different tag, use ``--tag``:

.. code-block:: bash

   # use the latest overall image instead of the per-harness latest
   launch.py --tag latest codex

   # fix the harness version (periodic refreshes still apply)
   launch.py --tag codex-0.125.0 codex

   # fix the image contents (use a registry digest)
   launch.py --backend podman --image-name ghcr.io/nichd-bspc/llm@sha256:… codex

   # refresh an existing local Podman image
   launch.py --backend podman --pull codex

A version tag such as ``codex-0.125.0`` fixes the harness version but not the
image contents. If you need to pin perfectly to all the image contents, use an
registry digest:

.. code-block:: bash

   launch.py --backend singularity --sif-path oras://ghcr.io/nichd-bspc/llm-sif@sha256:… codex


With Podman, the launcher already pulls when the registry has a newer image
than the local one the registry has a different image than the local one
Singularity manages its own registry cache; you can also use a downloaded local
SIF.

Use your own image
------------------

When developing locally or using other containers, specify the image name
(Podman) or SIF name (Singularity):

.. code-block:: bash

   # after running build.py locally
   launch.py --image-name llm-devcontainer codex

   # or another published image
   launch.py --image-name quay.io/org/container codex

   # or on Linux host, defaults to Singularity. Relative --sif-path values
   # are resolved relative to launch.py's directory, not the cwd.
   launch.py --sif-path $PWD/llm.sif codex
