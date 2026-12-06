.. _container-runtimes:

Podman, Docker, or Singularity?
===============================

Docker is a popular container runtime. Docker Engine itself is open source, but
Docker Desktop (the usual way to run Docker on a Mac) requires a paid
subscription for use at larger organizations such as NIH.

Podman is a drop-in replacement for Docker with a more permissive license.
Unlike Docker, Podman does not need to run containers as root. Install Podman
Desktop to use it.

Singularity is a different container runtime. A Singularity container can be
built from a Docker or Podman container. It also does not need to run as root.
It is already available on NIH HPC; see :nih:`NIH-specific` `Biowulf's
Singularity page <https://hpc.nih.gov/apps/singularity.html>`_.
