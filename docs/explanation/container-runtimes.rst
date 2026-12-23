.. _container-runtimes:

Podman, Docker, or Singularity?
===============================

Docker is a popular container runtime. Docker Engine itself is open source, but
Docker Desktop (the usual way to run Docker on a Mac) requires a paid
subscription for use at larger organizations.

Podman is a drop-in replacement for Docker with a more permissive license.
Unlike Docker, Podman does not need to run containers as root. Install Podman
Desktop to use it. :cmd:`launch.py` expects Podman to be in rootless mode; see
:ref:`ts-podman-rootful`.

Singularity is a different container runtime. A Singularity container can be
built from a Docker or Podman container. It also does not need to run as root.
It is commonly already available on HPC systems, where it is the practical
choice because Podman and Docker usually are not.

:cmd:`launch.py` supports Podman and Singularity only (``--backend
{podman,singularity}``); it does not drive Docker. It picks Podman on macOS and
Singularity on Linux by default. The published images are standard OCI images,
so you can still run them with Docker by hand (see
:ref:`run-containers-without-launch`), but you then lose the mount and
credential handling that :cmd:`launch.py` provides.
