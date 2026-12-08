.. _tools:

Reference
=========

Precise descriptions of the tools, options and files.

This repository provides four utility scripts. You'll usually only need
:file:`refresh.py` and :file:`launch.py`; use :file:`build.py` only if you want
to build your own image rather than use the hosted one.

Scripts
-------

.. list-table::
   :header-rows: 1
   :widths: 20 80

   * - Tool
     - Purpose
   * - :ref:`refresh`
     - Refresh your credentials and optionally push them to a remote system.
   * - :ref:`launch`
     - Launch a container running the LLM tool.
   * - :ref:`agentsview`
     - Launch a container that lets you explore your sessions across models,
       harnesses, and machines.
   * - :ref:`build`
     - Build container images (only required if you want to build your own;
       you can use our hosted images).

Files, variables and images
---------------------------

- :ref:`launchenv`: variables :cmd:`launch.py` sets inside the container.
- :ref:`credentials-and-mounts`: what is mounted, read-only or read-write, and
  the AWS credential modes.
- :ref:`config-files`: each agent's config and credential files.
- :ref:`environment-variables`: variables you set on the host, and where.
- :ref:`image-tags`: published tags, architectures and labels.
- :ref:`container-notes-terminology`: terms used throughout these docs.
- :ref:`changelog`: what changed, by date.

.. toctree::
   :hidden:

   refresh
   launch
   agentsview
   build
   launch-environment
   credentials-and-mounts
   config-files
   environment-variables
   image-tags
   glossary
   changelog
