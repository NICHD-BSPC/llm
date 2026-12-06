.. _container-notes-terminology:

Glossary
========

Throughout these docs we use the terms *local*, *remote*, *host*, and *native*.

- Local: the machine where you are logging in with a web browser, for example a
  laptop or desktop
- Remote: a host in a data center, such as an HPC cluster, without that browser-based
  flow available
- Host: the system running Podman/Docker/Singularity
- Native: running an agent tool directly on the host rather than inside a container

For example:

+------------+--------------------------------+---------------+--------+-------+
| Machine    | Running                        | Native?       | Local? | Host  |
+============+================================+===============+========+=======+
| Mac laptop | Codex in Podman container      | containerized | local  | macOS |
+------------+--------------------------------+---------------+--------+-------+
| HPC node   | Codex in Singularity container | containerized | remote | Linux |
+------------+--------------------------------+---------------+--------+-------+
| Mac laptop | Codex installed on macOS       | native        | local  | N/A   |
+------------+--------------------------------+---------------+--------+-------+
| HPC node   | Codex installed on Linux       | native        | remote | N/A   |
+------------+--------------------------------+---------------+--------+-------+
