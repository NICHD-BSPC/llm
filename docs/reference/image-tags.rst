.. _image-tags:

Image tags
==========

GitHub Actions publishes the Podman image to GHCR with these tags:

- ``sha-<git sha>`` points to the latest build of that commit. It can change.
- ``claude-<version>``, ``codex-<version>``, ``pi-<version>``, and
  ``omp-<version>`` are moving aliases. They point to the newest refreshed
  build of that version.
- ``claude-latest``, ``codex-latest``, ``pi-latest``, and ``omp-latest``
  point to the newest build for each harness
- ``latest`` (the newest overall build) on ``main``

The Singularity (SIF) image is published to the ``-sif`` GHCR package with the
same set of tags.

To see which tags and versions currently exist, browse the GHCR `package
versions page <https://github.com/NICHD-BSPC/llm/pkgs/container/llm/versions>`__.

Architectures
-------------

The container workflow builds native ``linux/amd64`` and
``linux/arm64`` images and publishes them under a single multi-arch tag, so
Podman on an Apple Silicon Mac pulls the native arm64 image automatically. The
Singularity SIF is built from the amd64 image only.

Image labels
------------

``io.github.nichd-bspc.llm.<tool>.version`` records the version pin requested
for each tool (``claude``, ``codex``, ``pi``, ``omp``). Claude's includes the
apt revision. Labels for unpinned local builds are empty.
``org.opencontainers.image.source`` is the GitHub repository URL.

See :ref:`images-created` for when these tags move and
:ref:`choose-image-version` to select one.
