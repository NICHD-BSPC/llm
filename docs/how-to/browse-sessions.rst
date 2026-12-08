.. _browse-sessions:

Browse your sessions
====================

Use :ref:`agentsview` to explore Claude, Pi, OMP and Codex sessions in a
browser. In the examples, ``HOST`` is a remote host you have SSH access to (for
example :nih:`NIH-specific` ``biowulf.nih.gov``).

Start the viewer
----------------

This starts the tool in a Podman container, collects the sessions from the
local host plus any additional configured hosts, and serves the tool on
localhost. Open the URL it prints to use the tool.

.. code-block:: bash

   # Serve on http://127.0.0.1:8080
   agentsview.py

   # Serve on http://127.0.0.1:9000 instead, and run in the background.
   # Stop later with `podman stop agentsview`
   agentsview.py --port 9000 --detach

   agentsview.py --remote HOST                  # local + HOST
   agentsview.py --remote HOST --remote vm      # local + two remotes
   agentsview.py --remote-only HOST             # just HOST

   # Log each ssh/rsync/podman command as it runs
   agentsview.py --verbose

Within the agentsview app, the Machine filter lets you choose between
local/remotes, and the list of sessions along the left side shows the hostname
for remote sessions.

Clean up
--------

The temp dir is removed when you stop the server with Ctrl-C or when it exits
on an error. But if the script is killed instead (e.g., ``kill PID`` or
``timeout``), the temporary directory (``agentsview-*`` under your system's
temp dir) is left behind and the container keeps running. Stop it with
:cmd:`podman stop agentsview` (or ``agentsview-HOST`` for remote-only) and remove
the directory by hand.

.. warning::

   Removing the temporary directory does **not** remove the remote sessions
   from your machine. agentsview archives every session it indexes into its
   data volume (``agentsview-data`` for combined, ``agentsview-data-HOST``
   for remote-only), and keeps them after the source files are gone. To delete
   that copy, stop the container and remove the volume:

   .. code-block:: bash

      podman stop agentsview
      podman volume rm agentsview-data          # or agentsview-data-HOST
