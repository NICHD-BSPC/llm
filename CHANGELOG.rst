.. _changelog:

Changelog
=========

2026-12-22
----------

- ``launch.py`` now warns when Podman is running in rootful mode, which weakens
  isolation and prevents mounted files from being owned by the container user.
  See :ref:`ts-podman-rootful` for how to switch to rootless mode, and
  :ref:`isolation-podman-rootless` for the security reasons.
- Docs on how to log in to Claude Code in a container without Bedrock and some
  troubleshooting. See :ref:`claude-login`.

2026-12-07
----------

- Documentation reorganization using the idea of `Diataxis
  <https://diataxis.fr/>`__. Old page URLs redirect to their new locations.
- OMP config files are now properly copied over with ``refresh.py --remote``.

2026-12-05
----------

- When the latest harness version tag has pointed to the same image for more
  than a week, it will now point to the latest image. Even if the harness
  version didn't change, there could still be system security fixes that have
  been included. ``launch.py`` now uses ``podman --pull=newer`` to make sure it
  picks up these tag moves.

- Build security is improved. The AWS CLI download is verified with PGP, npm
  installs use ``--ignore-scripts``, GitHub Actions are pinned by SHA, and
  container sessions no longer have passwordless sudo.

- Containers are scanned with Trivy. Any critical or high findings will block
  the PR and results are published to the build logs.

2026-11-18
----------

- Singularity containers now run with ``--pid`` and ``--ipc`` to isolate the
  process namespace in the container.

- Environment variables whose names contain a ``KEY``, ``TOKEN``, ``SECRET``,
  or ``PASSWORD`` segment (e.g. ``ANTHROPIC_API_KEY``,
  ``CLAUDE_CODE_OAUTH_TOKEN``), and proxy URLs with embedded credentials, are
  now passed via the private environment file.

2026-11-12
----------

Add fixes for Codex agents, which expect a binary in ``~/.codex`` to be running
a daemon. This daemon is now installed in a stable location in the container,
locked to the version of Codex installed in the container. This avoids errors
about agents not being able to be used due to version mismatches or OS
differences (a Linux container trying to use a macOS binary), and avoids Codex
trying to install the daemon on every container run.

2026-11-08
----------

- Singularity launches are more isolated. Host filesystems (``mount hostfs``),
  admin ``bind path`` entries, and the implicit current-directory mount are
  disabled. In addition, env vars ``SINGULARITY_``/``APPTAINER_`` ``BIND``,
  ``BINDPATH`` and ``MOUNT``, which are sometimes set by other tools to
  implicitly mount directories in the container, are stripped before running.
  Use ``--allow-host-binds`` to keep the bind variables, or use explicit
  ``--mount`` arguments. (Admin ``bind path`` entries were first disabled
  also. They are now allowed by default. To disable them for more isolation,
  use ``--no-site-binds``.)

- Host site policy directories (:file:`/etc/claude-code` for Claude Code,
  :file:`/etc/codex` for Codex) are mounted read-only into the container when
  they exist. Use ``--no-site-policy`` to skip them (at your own risk). This
  needs a directory to exist in the container already, so using this **requires
  an updated image for Singularity**.

2026-10-25
----------

Add ``refresh_macos_shortcut.sh`` to use in a macOS Shortcut, allowing
credential refresh with a keyboard shortcut.

2026-10-20
----------

Add ``agentsview.py``, to run
`agentsview <https://github.com/kenn-io/agentsview>`__ on local or (rsync-pulled)
remote agent sessions. This lets you explore current and historical sessions
from all harnesses supported in this repo.

2026-10-05
----------

Add support for the OMP (oh-my-pi) harness.

2026-09-28
----------

Changed how AWS profiles work, to be more secure. Now, there is a "managed
profile" made by ``refresh.py`` that is copied to the remote with ``refresh.py
--remote``. When running ``launch.py``, the managed profile is mounted
read-only into the container. The container's ``AWS_PROFILE`` is automatically
set to this managed profile.

This avoids putting the AWS SSO cache into the container.

Documentation has been updated to reflect this change.

The OpenAI Codex auth was also improved: turns out ``codex login`` doesn't seem
to pay attention to the token expiration, so now we're checking that
explicitly.


2026-07-18
----------

- Fix ``tools/reload-auth.ts`` pi extension to work with newer versions of pi
- Fix permissions and UID/GID when running podman. Previously, if the host
  user's UID was not 1000, then the container user's home directory would have
  a mixture of permissions, some from the mounts (which we could write to) and
  some baked into the image (which we couldn't). The main problem was that the
  entire home dir was not writeable, causing things like pi extension
  installation to fail because it couldn't write to the container's ``~/.npm``
  dir.
- In Dockerfile, bump ``nodejs`` version and pin ``npm`` version
- Fix claude installation in the container so it uses provided ``--certs`` when
  on a network using TLS interception.
- Clean up temp dir for singularity if used
- Create empty codex dir if none exists
- Code cleanup: streamline proxy handling; fix logger
  message; rm unreachable code

2026-07-03
----------

- Build arm64 containers for better performance on macOS Podman


2026-07-02
----------

- Add ``--ro`` flag to ``launch.py`` to protect subdirectories of the working
  directory and make them read-only
- Rename original ``--read-only``, which made the *entire* working directory
  read-only, to ``--global-read-only``.

2026-07-01
----------

- Add ``--mask`` flag to ``launch.py`` to hide sensitive subdirectories of the
  working directory from the container
- Update docs on Pi
- When running ``refresh.py``, also update the :file:`~/.pi/agent/auth.json`
  with the contents of :file:`~/.codex/auth.json`
- Add ``auth-reload`` extension for Pi to hot-reload ChatGPT
  subscription/enterprise auth

2026-06-28
----------

- Documentation updates

2026-06-21
----------

- Improve image tagging to support per-harness “latest” tags

2026-06-14
----------

- Make Singularity container tagging match Podman tagging

2026-06-05
----------

- Schedule routine image builds in GHA

2026-05-28
----------

- Update documentation to reflect the new Pi package hosting location.
- Add troubleshooting notes for some common issues.

2026-05-08
----------

- Revise AWS credentials handling to better support Pi

2026-05-04
----------

- Containers can now run Pi with proper config file handling.
- Upgrade container to Node.js 25.
- Optimize config file copying in ``refresh.py`` , in particular batched
  rsync calls
- Improve version tagging to include “latest” for all images

2026-05-02
----------

- Containers now automatically pull images via Podman if not available
  locally.
- Add documentation for using conda environments on macOS.

2026-05-01
----------

- Add support for ``LLM_MOUNTS`` env var for simplified mounting

2026-04-30
----------

- Add contributing guidelines, troubleshooting guide, and improve
  cross-linking between docs.
- Add tips for copying data into containers.
- Update Singularity-related comments and remove obsolete test code.

2026-04-29
----------

- Fix handling of home directories in Singularity containers, ensuring
  ``$HOME`` is properly set.
- Switch from npm-based installation of Claude Code to apt install
- Add ``claude-status.sh`` utility script.

2026-04-28
----------

- Add support for running containers in read-only mode via
  ``--read-only`` flag.

2026-04-27
----------

- Better versioning for container images with separate tags for
  different harness versions
- Simplify GitHub Actions workflows for building and publishing images.
- Improved Pi version detection and fallback installation logic.
- Fixed mount handling: stopped mounting
  ``~/.local/share/llm-devcontainer``, create codex directory if
  missing.

2026-04-26
----------

- Versioned container images

2026-04-25
----------

- Refactor env var handling, particularly for AWS Bedrock configuration.
  Better diagnostics for containerized Pi.
- Simplify ``build.py``
- Add support for named conda environments with a macOS-specific
  warning.

2026-04-24
----------

- Add Pi support
- Initial unit tests
- Container building improvements: more efficient Docker layers,
  improved architecture detection, cleaner argument parsing.

2026-04-23
----------

- Pass along environment variables (CLAUDE\ *, ANTHROPIC*, AWS\*) with
  proper defaults.
- Better path handling for Singularity, ``--cleanenv`` support, and
  warnings about nested mounts.
- Initial test framework

2026-04-22
----------

- Add support for injecting SSL certificates at build time and mounting
  them into containers
- Simplify Docker/Podman build process when certificates aren’t needed.
- Documentation improvements including CSS styling and initial Sphinx
  setup.
- Default image names now pull from ghcr.io registry.

2026-04-17
----------

- Set up GitHub Actions workflow for building and pushing container
  images to GitHub Container Registry (ghcr.io).

2026-04-16
----------

- Add initial tests for both Podman and Singularity
- Various CI adjustments for container user handling and naming
  conventions.

2026-04-15
----------

- Refactor launch system

2026-04-13
----------

- Initial release.
