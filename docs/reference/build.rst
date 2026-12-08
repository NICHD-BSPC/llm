.. _build:

:cmd:`build.py`
===============

Builds a local Podman image from this repo's :file:`Dockerfile`.

.. code-block:: bash

   ./build.py
   ./build.py --no-cache

.. sphinx_argparse_cli::
   :module: build
   :func: build_parser
   :prog: build.py
   :title: Options
   :no_default_values:

Notes
-----

- The default image name is ``llm-devcontainer`` (``--image-name``).
- The default platform matches the host architecture: ``linux/arm64`` on Apple
  Silicon, otherwise ``linux/amd64`` (``--arch``). Pass the same value to
  :cmd:`launch.py --arch`.
- Build cache is used by default; ``--no-cache`` forces a fresh build.
- Unpinned tools install their latest release when their install layer runs.
  ``--claude-version``, ``--codex-version``, ``--pi-version`` and
  ``--omp-version`` pin them. Claude takes an exact apt package version
  including its Debian revision (for example ``2.1.332-1``); OMP takes the
  release version without the leading ``v``.
- Certificates are used only if passed with ``--certs``. :cmd:`build.py` does
  not read ``LLM_DEVCONTAINER_CERTS``.
- Each tool is installed by its own script in :file:`docker/`, one layer per
  tool, run with :cmd:`bash -x`.
- Run it from a full checkout, at the repo root.

.. seealso::

   :ref:`build-images` for building and testing a custom image.
