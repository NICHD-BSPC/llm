.. _add-an-agent:

Add a new agent
===============

Checklist for supporting a new agent in the container and :file:`launch.py`.

Image and CI
------------

- Install it in the :file:`Dockerfile`.
- Add version resolution to :file:`.ci/tool_versions.py`, a build option to
  :file:`build.py`, and a corresponding Dockerfile arg and version label.
- In :file:`.github/workflows/main.yml`, pass the resolved version to both
  architectures, assert the installed version, and add a
  ``publish_harness_tags`` call so ``<tool>-latest`` and ``<tool>-<version>``
  tags are published.

:file:`launch.py`
-----------------

- Add credential paths to ``CREDENTIAL_PATHS``.
- Add the command and credentials reference to ``SUBCOMMAND_CONFIG``, and
  append the credentials to its ``shell`` entry as well.
- Add a per-harness default tag to ``DEFAULT_IMAGE_TAGS``.
- Add a ``Launcher.setup_<tool>_config()`` method if the tool's config
  directory or files need to exist before mounting.
- If using Bedrock, add a detection method to ``Launcher._bedrock_enabled()``.
  Make up a new env var if needed.
- Pass variables through ``Launcher._host_env_with_prefixes()`` if relevant.

:file:`refresh.py`
------------------

If :ref:`refresh` should manage its credentials, add them to
``CREDENTIAL_PATHS`` in :file:`refresh.py` and to the ``--kind`` choices.

Documentation
-------------

- :ref:`config-files`: credential and config files.
- :ref:`environment-variables`: any new host variable.
- :ref:`launchenv` and :ref:`credentials-and-mounts`: anything the launcher
  now sets or mounts.
- A ``configure-<agent>`` how-to, and a tab in :ref:`tutorial-bedrock-agent`
  if it uses Bedrock.
- :ref:`troubleshooting` and :ref:`changelog`.
