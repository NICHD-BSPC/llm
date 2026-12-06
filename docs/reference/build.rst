.. _build:

``build.py``
============

Builds a local Podman image.

- Builds a Podman image from this repo's :file:`Dockerfile`
- Supports ``--no-cache``, ``--dry-run``, ``--image-name``, ``--arch``,
  ``--certs``, ``--repository-url``, and these options to fix the version of
  each harness: ``--claude-version``, ``--codex-version``, ``--pi-version``,
  and ``--omp-version``

.. code-block:: bash

   ./build.py
   ./build.py --no-cache

See :doc:`/developer`. Image maintainers should keep a full checkout
and run :cmd:`./build.py` from the repo root.
