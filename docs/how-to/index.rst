How-to guides
=============

Task-oriented guides for readers who already know the basics. New? Start with
the :doc:`tutorials </tutorials/index>` instead.

Set up
------

- :ref:`getscripts`: get :file:`launch.py`, :file:`refresh.py` and
  :file:`agentsview.py` onto your ``PATH``.
- :ref:`set-up-aws-sso`: one-time AWS SSO setup for Bedrock agents.
  network.

.. toctree::
   :hidden:

   install-scripts
   set-up-aws-sso

Everyday use
------------

- :ref:`refresh-credentials`: refresh locally, push to a remote, or fix
  expired credentials mid-session.
- :ref:`run-on-remote-host`: run any agent on an HPC host.
- :ref:`refresh-macos-shortcut`: push credentials from a keyboard shortcut.
- :ref:`browse-sessions`: explore past sessions in agentsview.

.. toctree::
   :hidden:

   refresh-credentials
   run-on-remote-host
   refresh-from-macos-shortcut
   browse-sessions

Control the container
---------------------

- :ref:`mount-and-protect-files`: add directories, make them read-only, or
  hide them.
- :ref:`conda-only-linux`: give the agent tools from a conda environment.
- :ref:`choose-image-version`: pin, update or replace the image.
- :ref:`run-containers-without-launch`: use the images directly.

.. toctree::
   :hidden:

   mount-and-protect-files
   use-conda-envs
   choose-image-version
   run-containers-without-launch

Configure an agent
------------------

- :ref:`config-codex`
- :ref:`config-claude`
- :ref:`config-pi`
- :ref:`config-omp`

.. toctree::
   :hidden:

   configure-codex
   configure-claude-code
   configure-pi
   configure-omp

Bearer tokens
-------------

- :ref:`bedrock-keys`: for clients that don't use the AWS SDK.

.. toctree::
   :hidden:

   use-bedrock-bearer-token

Troubleshooting
---------------

- :ref:`troubleshooting`: look up an error message or symptom.
- :ref:`enterprise-certificates`: fix TLS errors on a VPN or intercepting

.. toctree::
   :hidden:

   troubleshooting
   use-enterprise-certificates

Developers
----------

- :ref:`build-images`: build, test and convert a custom image.
- :ref:`add-an-agent`: checklist for supporting a new harness.

.. toctree::
   :hidden:

   developers/build-images
   developers/add-an-agent
