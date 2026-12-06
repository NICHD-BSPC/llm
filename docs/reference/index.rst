.. _tools:

Reference
=========

Precise descriptions of the tools, options and files.

This repository provides four utility scripts:

1. :file:`refresh.py` refreshes local credentials and can copy them to a remote host
2. :file:`launch.py` starts agents inside a container
3. :file:`agentsview.py` provides a browser view of agent sessions
4. :file:`build.py` builds the container image itself

You'll usually only need :file:`refresh.py` and :file:`launch.py`.

Use :file:`build.py` only if you want to build your own image rather than use
the hosted one.

.. toctree::
   :maxdepth: 1

   refresh
   launch
   launch-environment
   credentials-and-mounts
   agentsview
   build
   config-files
   environment-variables
   image-tags
   glossary
   changelog
