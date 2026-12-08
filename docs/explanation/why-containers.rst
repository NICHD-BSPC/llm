.. _containers:

.. _why-containers:

Why containers?
===============

What's a container?
-------------------

A container is a lightweight, isolated collection of software. You build a
container image, which includes an operating system and whatever software you
need, and then run that image as a container.

Containers add setup overhead, but they provide strong isolation from the rest
of the system.

Why containers for running agents?
----------------------------------

Without a container, agent tools generally have read access to the entire host
filesystem. If you have PII or sensitive information anywhere on the system, it
could potentially be exposed to agents.

Codex and Claude Code both support sandboxing. Pi and OMP do not. Even with
a sandbox, the configuration of sandboxes can be finicky, and varies by
harness. In practice, using a sandbox still requires vigilant monitoring of the
model's requests and careful management of allow/deny lists in respective
agents' config files to avoid exposing private information. With no
standardized config format, it's tricky to maintain this.

The primary challenge is that these tools usually need access to standard
binaries like :cmd:`git` and :cmd:`ls`, which are outside the working directory
and therefore if we completely restricted *all* read access, these binaries
couldn't be used.

The solution is to run them in a container. Running inside a container uses the
principle of least privilege, narrowing exposure to the mounted workspace and
the small set of config paths (here, this is done by :ref:`launch`). Tools such
as :cmd:`git` and :cmd:`ls` are installed inside the container, so the agent
does not need to read them from the host.

In practice, containers reduce the blast radius of problems caused by agents,
at the expense of additional complexity. The entire goal of this repo is to
make that additional complexity as easy to deal with as possible.

Because the container already provides isolation, Codex's own sandbox is
disabled inside the container with ``--sandbox danger-full-access``. The
container boundary replaces the built-in sandbox rather than layering on top of
it.

Another solution would be to run in a full virtual machine (VM) but this ends
up being a lot more overhead than a container, and doesn't work on a remote
system such as a shared HPC cluster.

.. warning::

   These containers do NOT lock down network access -- they are primarily
   intended to lock down inappropriate filesystem access. See
   :ref:`isolation-limits` for everything they do not protect against.
