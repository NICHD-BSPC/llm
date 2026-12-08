.. _agentsview:

:cmd:`agentsview.py`
====================

Browse Claude, Pi, OMP, and Codex sessions using
`agentsview <https://github.com/kenn-io/agentsview>`__ running in a Podman image.

By default, this serves on localhost port 8080, so visit 127.0.0.1:8080 in
a browser to explore the interface. If any of the supported harnesses have
existing directories, they will be mounted read-only into the container for
exploration.

The `agentsview docs <https://www.agentsview.io/>`__ describe all sorts of ways to
explore sessions. This includes things like cost, flagging issues, search all
transcripts to find that thing you were working on 6 weeks ago, and look for
trends. All data stays local, and telemetry is disabled.

.. sphinx_argparse_cli::
   :module: agentsview
   :func: build_parser
   :prog: agentsview.py
   :title: Options
   :no_default_values:

Behavior
--------

The script rewrites :file:`/data/config.toml` on every run. This is needed to
configure the local and remote sessions, but it means that settings changed in
the agentsview UI are not saved between runs.

For remote hosts, the script checks for available session paths over SSH,
pulls a snapshot for each host with rsync into a private temporary directory,
and removes it when the foreground server exits. Run again to refresh.
``--remote`` is repeatable; ``--remote-only`` serves one remote without local
sessions. Both take plain hostnames; ``--user`` applies to every remote.
``--detach`` is local-only. Symlinked session directories on the remote are
followed, and pulled paths are checked before the container starts.

.. seealso::

   :ref:`browse-sessions`
