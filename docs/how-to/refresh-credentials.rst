.. _refresh-credentials:

Refresh credentials
===================

Run :ref:`refresh` on your local machine whenever credentials expire.

Codex credentials in :file:`~/.codex/auth.json` and Bedrock role credentials
both expire periodically. In the examples, ``HOST`` is your remote host (for
example :nih:`NIH-specific` ``biowulf.nih.gov``).

Refresh locally
---------------

.. code-block:: bash

   refresh.py

This logs in to Codex and AWS SSO if needed (opening a browser), and writes the
managed AWS bundle to :file:`~/.aws/llm-export`. If you only use one kind of
agent, limit it with ``--kind``; see :ref:`refresh-kind`:

.. code-block:: bash

   refresh.py --kind codex    # Codex only, no AWS login

Push to a remote host
---------------------

.. code-block:: bash

   refresh.py --remote HOST

This refreshes locally, then copies the credential files (including the
managed AWS bundle) to the same paths on the remote. The local SSO cache is
not transferred.

- **Different username on the remote:** add ``--user USERNAME``.
- **Only some agents:** add ``--kind codex`` (or ``claude``, ``pi``); see
  :ref:`refresh-kind` for what each covers.
- **Also copy your agent config** (settings, skills, extensions), for example
  the first time you use a new remote: add ``--full``. Check what that will
  copy first:

  .. code-block:: bash

     refresh.py --show-files
     refresh.py --full --remote HOST

- **Push Codex credentials but leave the remote's AWS bundle alone**, for
  example when the remote has its own AWS setup: add ``--no-export-creds``.

Streamline hourly remote refreshes
----------------------------------

The exported AWS credentials expire about every hour and cannot be refreshed
on the remote (see :ref:`aws-credential-flow`), so when you work remotely,
push again about once an hour. To make that quick:

1. Set up an SSH key for the remote host, and run the SSH agent with that key
   loaded, so :cmd:`rsync` doesn't prompt.
2. Create an alias in your local shell config:

   .. code-block:: bash

      alias r='refresh.py --remote HOST'

Then it is a matter of running ``r`` on the local machine once an hour.

To run it from a keyboard shortcut instead, see :ref:`refresh-macos-shortcut`.

Refreshing mid-session
----------------------

If you get a message mid-session about expired credentials, run
:cmd:`refresh.py` on the host (with ``--remote HOST`` if the container runs
remotely) and retry the prompt (often just the message, "continue" is
sufficient). If the agent still uses expired credentials, follow
:ref:`ts-credentials-expired`. For why the refresh must happen outside the
container, see :ref:`container-notes-login-model`.

Use a specific AWS profile
--------------------------

:cmd:`refresh.py` reads credentials from your SSO *source* profile and writes
them to the managed ``llm-export`` profile. If you have more than one profile,
or you don't want to rely on ``AWS_PROFILE`` being exported, say which to use:

.. code-block:: bash

   refresh.py --aws-profile AWSPowerUserAccess-00001

How the source profile is chosen is described in :ref:`refresh-aws-profile`;
where ``AWS_PROFILE`` should be set is in :ref:`env-aws-profile`. A valid
managed bundle takes priority over an inherited host ``AWS_PROFILE`` inside the
container; use :cmd:`launch.py --env AWS_PROFILE=...` to request a different one.

.. _refresh-remote-sessions:


Re-authenticate manually
------------------------

At any point, running this on a local machine opens a browser for
reauthentication:

.. code-block:: bash

   aws sso login

For a Bedrock bearer token instead of the managed profile, see
:ref:`bedrock-keys`.
