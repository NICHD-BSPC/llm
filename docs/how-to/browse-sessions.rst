.. _browse-sessions:

Browse your sessions
====================

Use :ref:`agentsview` to explore Claude, Pi, OMP and Codex sessions in a
browser.

Start the viewer
----------------

.. code-block:: bash

   # Serve on http://127.0.0.1:8080
   agentsview.py

   # Serve on http://127.0.0.1:9000 instead, and run in the background.
   # Stop later with `podman stop agentsview`
   agentsview.py --port 9000 --detach

   agentsview.py --remote biowulf.nih.gov                    # local + biowulf.nih.gov
   agentsview.py --remote biowulf.nih.gov --remote vm        # local + two remotes
   agentsview.py --remote-only biowulf.nih.gov               # just biowulf.nih.gov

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
``podman stop agentsview`` (or ``agentsview-HOST`` for remote-only) and remove
the directory by hand. Symlinked session directories on the remote are
followed, and pulled paths are checked before starting the container.

.. warning::

   Removing the temporary directory does **not** remove the remote sessions
   from your machine. agentsview archives every session it indexes into its
   data volume (``agentsview-data`` for combined, ``agentsview-data-HOST``
   for remote-only), and keeps them after the source files are gone. To delete
   that copy, stop the container and remove the relevant Podman volume.
