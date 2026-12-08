Explanation
===========

Background and rationale: why things work the way they do.

- :ref:`why-containers`: what containers protect against, and why not just
  use an agent's own sandbox.
- :ref:`container-runtimes`: Podman, Docker and Singularity, and which ones
  :cmd:`launch.py` uses.
- :ref:`container-notes-login-model`: why logins happen on the local machine
  and credentials are copied.
- :ref:`aws-credential-flow`: source and managed profiles, and how refreshed
  credentials reach a running container.
- :ref:`container-notes-persistent-mounts`: what is mounted, how secrets are
  passed, and the limits of the isolation.
- :ref:`images-created`: how CI builds the images and when tags move.
- :ref:`tips`: general advice on working with coding agents.

.. toctree::
   :hidden:

   why-containers
   container-runtimes
   login-model
   aws-credential-flow
   isolation
   images-and-tags
   working-with-agents
