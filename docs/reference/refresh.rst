.. _refresh:

``refresh.py``
==============

Refreshes credentials locally, and optionally copies them to a remote host.

- Refreshes Codex authentication (:file:`~/.codex/auth.json`). This is mounted inside running Codex containers, so they will see the new credentials when refreshed.
- Refreshes AWS SSO credentials and exports a managed profile bundle under
  :file:`~/.aws/llm-export`. The bundle is used via ``credential_process`` so
  containers can read refreshed credentials; see :ref:`config-aws-export` for
  why this indirection exists.
- Converts the OpenAI auth tokens in :file:`~/.codex/auth.json` to
  a Pi-compatible format and stores in :file:`~/.pi/agent/auth.json` so that Pi
  can use ChatGPT Enterprise within a container. This needs the
  :ref:`auth-reload <pi-auth-reload>` extension installed.
- Optionally pushes refreshed credentials to a remote host (such as NIH's Biowulf).
- Optionally pushes entire config directories to remote.
- Optionally prints Bedrock bearer-token exports for tools that do not use the AWS SDK.

Options
-------

``--remote HOST``
   Push refreshed credentials to ``HOST`` with rsync.

``--kind KIND``
   Refresh only one kind of credential (for example ``codex``).

``--full``
   With ``--remote``, also push entire agent config directories. Use
   ``--show-files`` to list what would be pushed.

``--aws-profile PROFILE``
   AWS source profile for this run; see :ref:`refresh-aws-profile`.

``--no-export-creds``
   Skip creating and transferring the managed AWS export for this invocation.

``--bedrock-export``
   Print Bedrock bearer-token exports (see :ref:`bedrock-keys`).

``--no-export-creds`` removes :file:`~/.aws/llm-export` from that invocation's
remote transfer set, even if a stale bundle already exists locally. It does not
delete an older bundle already present on the remote.

``--bedrock-export`` is a separate execution mode. It ignores ``--kind`` and
``--remote`` and does not enter the normal credential-refresh or transfer
workflow.

See :cmd:`refresh.py -h` for the full list.

.. _refresh-aws-profile:

Selecting the AWS source profile
--------------------------------

:cmd:`refresh.py` reads credentials from a *source* profile and writes them to
the managed ``llm-export`` *destination* profile. The source profile is
resolved once per run, in this order:

1. ``--aws-profile PROFILE``
2. an inherited ``AWS_PROFILE`` environment variable
3. otherwise, normal AWS CLI default-profile behavior

The resolved profile is used consistently for the credential expiration check,
:cmd:`aws sso login`, the process-format credential export, and Bedrock
bearer-token generation. The selected source profile name and the destination
profile name are logged; credential values never are.

There is no separate profile configuration file for this tool -- use the AWS
CLI's own profiles.
.. seealso::

   :ref:`refresh-credentials` for task-oriented examples, and
   :ref:`refresh-macos-shortcut` to run it from a Shortcut.
