.. _container-notes-terminology:

Glossary
========

Machines and modes
------------------

Throughout these docs we use the terms *local*, *remote*, *host*, and *native*.

Local
   The machine where you are logging in with a web browser, for example a
   laptop or desktop.

Remote
   A host in a data center, such as an HPC cluster, without that browser-based
   flow available.

Host
   The system running Podman or Singularity.

Native
   Running an agent tool directly on the host rather than inside a container.

For example:

+------------+--------------------------------+---------------+--------+-------+
| Machine    | Running                        | Mode          | Local? | Host  |
+============+================================+===============+========+=======+
| Mac laptop | Codex in Podman container      | containerized | local  | macOS |
+------------+--------------------------------+---------------+--------+-------+
| HPC node   | Codex in Singularity container | containerized | remote | Linux |
+------------+--------------------------------+---------------+--------+-------+
| Mac laptop | Codex installed on macOS       | native        | local  | N/A   |
+------------+--------------------------------+---------------+--------+-------+
| HPC node   | Codex installed on Linux       | native        | remote | N/A   |
+------------+--------------------------------+---------------+--------+-------+

Other terms
-----------

Harness
   The agent program that talks to a model and runs tools on your behalf:
   Codex CLI, Claude Code, Pi or OMP. The model itself (for example a GPT or
   Claude model) is separate; some harnesses can use several models.

Source profile
   Your own AWS SSO profile (for example ``AWSPowerUserAccess-00001``), which
   :cmd:`refresh.py` reads credentials from. See :ref:`aws-credential-flow`.

Managed profile
   The ``llm-export`` AWS profile that :cmd:`refresh.py` creates and
   :cmd:`launch.py` selects inside the container. It only reads the exported
   short-lived credentials.

Bundle
   The directory :file:`~/.aws/llm-export`, holding the managed profile's
   :file:`config` and :file:`credentials.json`. It is what gets mounted into
   the container and pushed to remotes. See :ref:`ref-config-aws`.

SIF
   Singularity Image Format: the single-file image that Singularity runs. The
   published SIF is built from the same image as the Podman one. See
   :ref:`images-created`.

Site policy
   Settings that system administrators enforce for Claude Code or Codex via
   files in :file:`/etc/claude-code` or :file:`/etc/codex` on the host. See
   :ref:`site-policy`.

Podman machine
   On macOS, the Linux virtual machine that Podman runs containers in. Podman
   Desktop starts it; :cmd:`podman machine start` and :cmd:`podman machine
   list` control it from the terminal. Host directories are only visible to
   containers if the machine mounts them (see :ref:`conda-only-linux`).
