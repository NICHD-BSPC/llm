.. _environment-variables:

Host environment variables
==========================

Environment variables that you set **on the host**. For variables that
:cmd:`launch.py` sets *inside* the container, see :ref:`launchenv`.

In the tables, **Where** says which machine to set the variable on: *local* is
the machine where you log in with a browser, *remote* is a host such as
an HPC cluster. See the :ref:`glossary <container-notes-terminology>`.

Agent switches
--------------

.. list-table::
   :header-rows: 1
   :widths: 24 10 16 50

   * - Variable
     - Where
     - Read by
     - Meaning
   * - ``CLAUDE_CODE_USE_BEDROCK``
     - local, remote
     - :cmd:`launch.py`, Claude Code
     - Set to ``1`` to use Claude Code with Amazon Bedrock. Makes
       :cmd:`launch.py` add the AWS credential mounts; see
       :ref:`credentials-and-mounts`.
   * - ``CLAUDE_CODE_NO_FLICKER``
     - local, remote
     - Claude Code
     - Set to ``1`` to use Claude Code's `fullscreen rendering
       <https://code.claude.com/docs/en/fullscreen>`__, which redraws in an
       alternate screen without flicker. Passed through because it starts
       with ``CLAUDE_CODE``; see :ref:`launchenv`.
   * - ``PI_USE_BEDROCK``
     - local, remote
     - :cmd:`launch.py`, Pi
     - Set to ``1`` to use Pi with Amazon Bedrock. See :ref:`config-pi`.
   * - ``OMP_USE_BEDROCK``
     - local, remote
     - :cmd:`launch.py`, OMP
     - Set to ``1`` to use OMP with Amazon Bedrock. See :ref:`config-omp`.

For ``shell``, any of the three ``*_USE_BEDROCK`` variables enables the AWS
mounts.

Launcher defaults
-----------------

.. list-table::
   :header-rows: 1
   :widths: 28 10 16 46

   * - Variable
     - Where
     - Read by
     - Meaning
   * - ``LLM_DEVCONTAINER_CERTS``
     - local, remote
     - :cmd:`launch.py`
     - Default for ``--certs``: path to a PEM CA bundle for enterprise TLS
       interception. See :ref:`enterprise-certificates`.
   * - ``LLM_DEVCONTAINER_MOUNTS``
     - local, remote
     - :cmd:`launch.py`
     - Shell-style, space-separated list of mount specs, applied in addition to
       ``--mount``. See :ref:`mount-and-protect-files`.
   * - ``http_proxy``, ``https_proxy`` (and upper-case forms)
     - local, remote
     - :cmd:`launch.py`
     - Passed through to the container. Proxy URLs containing credentials go
       through the private environment file.
   * - ``SINGULARITY_BIND``, ``SINGULARITY_BINDPATH``, ``SINGULARITY_MOUNT`` (and ``APPTAINER_`` forms)
     - remote
     - :cmd:`singularity`
     - **Removed** by :cmd:`launch.py` unless you pass ``--allow-host-binds``;
       see :ref:`launch-singularity-flags`.

Refreshing and the macOS Shortcut
---------------------------------

.. list-table::
   :header-rows: 1
   :widths: 28 10 16 46

   * - Variable
     - Where
     - Read by
     - Meaning
   * - ``LLM_REMOTE_HOST``
     - local
     - :file:`refresh_macos_shortcut.sh`
     - Required. Remote host to push credentials to (``--remote``).
   * - ``LLM_REMOTE_USER``
     - local
     - :file:`refresh_macos_shortcut.sh`
     - Username on the remote (``--user``); defaults to ``$USER``.
   * - ``LLM_REFRESH_SCRIPT``
     - local
     - :file:`refresh_macos_shortcut.sh`
     - Required. Full path to :file:`refresh.py`. See
       :ref:`refresh-macos-shortcut`.
   * - ``CODEX_AUTH_PATH``
     - local
     - :cmd:`refresh.py`
     - Override the path to Codex's :file:`auth.json` (default
       :file:`~/.codex/auth.json`).
   * - ``PI_AUTH_PATH``
     - local
     - :cmd:`refresh.py`
     - Override the path of the Pi-format :file:`auth.json` that
       :cmd:`refresh.py` writes (default :file:`~/.pi/agent/auth.json`).

``AWS_PROFILE`` is also read by :cmd:`refresh.py`; see below.

agentsview
----------

.. list-table::
   :header-rows: 1
   :widths: 28 10 16 46

   * - Variable
     - Where
     - Read by
     - Meaning
   * - ``AGENTSVIEW_TELEMETRY_ENABLED``
     - local
     - :cmd:`agentsview.py`
     - Telemetry is off by default. Set to ``1`` to opt in.

.. _env-aws-profile:

``AWS_PROFILE``
---------------

Which profile to use depends on where you are.

.. list-table:: Where should ``AWS_PROFILE`` be set?
   :header-rows: 1
   :widths: 22 28 50

   * - Where
     - ``AWS_PROFILE``
     - What to do
   * - Local machine (where you log in through a browser)
     - Your SSO source profile, for example
       ``AWSPowerUserAccess-00001`` (an example name; yours depends on your
       role and account number)
     - Set it in your shell, **or** leave it unset and pass
       :cmd:`refresh.py --aws-profile PROFILE`. Never use ``llm-export`` as the
       source.
   * - Remote host
     - Leave unset
     - Run :cmd:`refresh.py --remote HOST` on the local machine. It copies the
       managed ``llm-export`` destination bundle to the remote host.
   * - Container (local or remote)
     - ``llm-export``, selected automatically by :cmd:`launch.py`
     - Do not set it yourself. Only use :cmd:`launch.py --env AWS_PROFILE=...`
       when intentionally overriding the managed profile.

Thus, a typical setup has ``AWS_PROFILE=AWSPowerUserAccess-00001`` on your
laptop, no ``AWS_PROFILE`` on the remote host, and an automatically selected
``AWS_PROFILE=llm-export`` inside the container.

The following diagram illustrates this behavior:

.. image:: /images/aws-profiles.excalidraw.png

For the underlying concepts, see :ref:`aws-credential-flow`. For how
:cmd:`launch.py` chooses between profile and static credentials, see
:ref:`credentials-and-mounts`.

``AWS_REGION``
--------------

AWS region for Bedrock, for example ``us-east-1``. Set it on the local machine
and on any remote host where you launch a Bedrock agent. Read by the AWS SDK
inside the container (host ``AWS_*`` variables are passed through when Bedrock
is enabled; see :ref:`launchenv`) and by :cmd:`refresh.py` as a fallback when
the profile has no region.

.. _env-bedrock-token:

``AWS_BEARER_TOKEN_BEDROCK``
----------------------------

A fixed Bedrock bearer token, for clients that do not use the AWS SDK. Produce
one with :cmd:`eval "$(refresh.py --bedrock-export)"`; see :ref:`bedrock-keys`.
When passed to the container it goes through the private environment file; see
:ref:`launch-sensitive-values`.

