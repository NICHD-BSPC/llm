.. _refresh-credentials:

Refresh credentials
===================

Run :ref:`refresh` on your local machine whenever credentials expire. Codex
credentials in :file:`~/.codex/auth.json` and Bedrock role credentials both
expire periodically.

Common invocations
------------------

Refresh codex & aws locally:

.. code-block:: bash

   refresh.py

Refresh all and push credentials to a remote system. This exports the managed
AWS session credential bundle to :file:`~/.aws/llm-export` on the remote. The
local SSO cache is not transferred:

.. code-block:: bash

   refresh.py --remote biowulf.nih.gov

Only refresh codex, and push to remote system:

.. code-block:: bash

   refresh.py --kind codex --remote biowulf.nih.gov

Skip creating and transferring the managed AWS export for this invocation:

.. code-block:: bash

   refresh.py --no-export-creds --remote biowulf.nih.gov


Refresh all, push credentials **as well as entire agent config dirs** to remote system:

.. code-block:: bash

   refresh.py --full --remote biowulf.nih.gov

See what files will be pushed with ``--full``:

.. code-block:: bash

   refresh.py --show-files

Export a temporary Bedrock token, which can be used for other tools that don't
support AWS SSO:

.. code-block:: bash

   eval "$(refresh.py --bedrock-export)"


Use a specific AWS source profile for this run, rather than whatever
``AWS_PROFILE`` says:

.. code-block:: bash

   refresh.py --aws-profile AWSPowerUserAccess-00001

While a container is running
----------------------------

Run :cmd:`refresh.py` on the host (with ``--remote HOST`` if the container runs
remotely) and retry the prompt. You don't need to recreate the container. If the
agent still uses expired credentials, follow :ref:`ts-credentials-expired`. For
why the refresh must happen outside the container, see
:ref:`container-notes-login-model`.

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
container; use ``launch.py --env AWS_PROFILE=...`` to request a different one.

.. _refresh-remote-sessions:

Remote sessions
---------------

The short-lived credentials expire about every hour and cannot be refreshed on
the remote (see :ref:`aws-credential-flow`). If you work on a remote machine,
run :ref:`refresh` with ``--remote HOST`` about once an hour. Only the managed
export bundle is copied; the local :file:`~/.aws/sso` cache is never
transferred.

To streamline this:

- set up an SSH key on the remote host
- run the ssh agent with that key loaded
- create an alias like ``alias r='refresh.py --remote biowulf.nih.gov'`` (or
  whatever host you are working on)

Then it is a matter of running ``r`` on the local machine once an hour.

Re-authenticate manually
------------------------

At any point, running this on a local machine opens a browser for
reauthentication:

.. code-block:: bash

   aws sso login
