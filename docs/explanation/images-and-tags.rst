.. _images-created:

How images are built and tagged
===============================

This repo uses GitHub Actions to automatically build images on each change to
the code and tests those images (to the extent that it can, without real
credentials to test models). The workflow also runs on a daily schedule, so the
images are rebuilt regularly even when the code hasn't changed. This picks up
new releases of Codex, Claude Code, Pi, and OMP, as well as upstream package and
base-image updates.

.. note::

   You should NOT update the harnesses yourself, since as soon as you exit the
   container you'll lose those changes. See :ref:`choose-image-version`.

The `main workflow
<https://github.com/NICHD-BSPC/llm/tree/main/.github/workflows/main.yml>`__
builds a Podman container using the `Dockerfile
<https://github.com/nichd-bspc/llm/tree/main/Dockerfile>`__ as the
specification (which, among other things, includes installation of Codex,
Claude Code, Pi, and OMP). It saves this as a Docker Archive tarball, which is
then passed to Singularity to convert it into the Singularity Image Format (SIF).

When this happens on code in the ``main`` branch, both images are pushed to the
`GitHub Container Registry (GHCR)
<https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry>`__.

See :ref:`image-tags` for the list of tags.

When ``latest`` tags move
-------------------------

The GitHub Actions workflow rebuilds the images every day. The overall
``latest`` tag follows each successful build on ``main``. The per-harness
``<harness>-latest`` and ``<harness>-<version>`` aliases move in two cases:

- A new harness version is released.
- The image behind the alias becomes "stale" (here, no harness version updates
  in more than 1 week)

The threshold is set by ``ALIAS_REFRESH_DAYS`` in :file:`.ci/publish_tags.py`.
Successful daily builds refresh these aliases once that threshold is reached,
so system packages are updated even without a new harness release. To ship an
urgent fix immediately, a maintainer can select ``refresh_aliases`` on a manual
workflow run.

:ref:`launch` uses the per-harness alias by default (for example,
``codex-latest``). Therefore, you must pull a new image when the staleness
threshold is reached or a harness releases a new version. With Podman, the
launcher does this for you; see :ref:`choose-image-version` for pinning and
forcing a pull.

.. _ci-version-pinning:

Version pinning in CI
---------------------

CI resolves the latest versions once per workflow run using
:file:`.ci/tool_versions.py`: Claude from its stable apt repository, Codex and
Pi from npm's ``latest`` channel, and OMP from GitHub's latest release. Both
architectures then install those exact versions and assert the installed
versions before publishing, so the two architectures can't drift apart. The
resolved versions are kept in the ``tool-versions`` workflow artifact
(:file:`tool-versions.json`) and recorded in image labels; see
:ref:`image-tags`.

Multi-arch builds, versions and labels
--------------------------------------

The GitHub Actions workflow first builds and tests the Podman image, then
derives the version tags by running the built container and reading ``claude
--version``, ``codex --version``, ``pi --version``, and ``omp --version``. The
Singularity phase then converts that same tested Podman image into a SIF
artifact.

The workflow also sets ``org.opencontainers.image.source`` to the GitHub
repository URL so the GHCR package stays linked to the repository and inherits
its permissions and visibility.
