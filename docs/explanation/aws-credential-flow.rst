.. _aws-credential-flow:

How AWS credentials reach the container
=======================================

Why AWS SSO?
------------

Amazon Bedrock models (used here by Claude Code, Pi and OMP) are reached
through AWS, and AWS SSO is how a person, rather than a long-lived access key,
gets AWS credentials. Codex with ChatGPT Enterprise does not involve AWS at
all.

Setting up AWS SSO allows any tool using the AWS SDK to authenticate as well.
That gives you lots of flexibility to use many parts of AWS, not just limited
to LLM usage.

It is possible to use Azure Foundry or Google Vertex AI hosted models in
a similar fashion, as well as Azure or Google Cloud Platform instead of AWS,
but that is not documented here yet.

Source and managed profiles
---------------------------

Your SSO profile is the *source* from which :cmd:`refresh.py` obtains
credentials; you create it once in :ref:`set-up-aws-sso`. From it,
:cmd:`refresh.py` automatically creates a *managed profile*, ``llm-export``,
that only :cmd:`launch.py` and :cmd:`refresh.py` use.

The managed profile is minimal: it gives the running container only
*short-lived* role credentials (typically valid for about an hour), mounted
read-only. Your SSO login, the SSO token cache, and any other AWS profiles stay
on the host, unavailable to the container. These short-lived credentials still
carry the full permissions of your role (e.g., PowerUser) until they expire --
they are not restricted to Bedrock. See :ref:`isolation-limits`.

See :ref:`env-aws-profile` for where each profile is set, and the diagram there.

.. _config-aws-export:

How Bedrock credentials reach the container
-------------------------------------------

The AWS SDK running *inside* a container cannot perform an SSO login, because
that needs a browser and a localhost redirect (see
:ref:`container-notes-login-model`). So the container has to use credentials
that the local host has already obtained.

To handle this, :ref:`refresh` does the following on the local host:

1. Ensures the SSO session is valid (running :cmd:`aws sso login` if needed).
2. Runs :cmd:`aws configure export-credentials --format process` to obtain the
   current short-lived role credentials (access key, secret, session token, and
   an ``Expiration``) as JSON (technically this is "process-provider" formatted
   JSON, which is what we need in this case).
3. Writes that JSON to
   :file:`~/.aws/llm-export/credentials.json`.
4. Writes the ``llm-export`` profile to
   :file:`~/.aws/llm-export/config`, whose ``credential_process`` simply
   prints that file to stdout:

   .. code-block:: ini

      [profile llm-export]
      credential_process = sh -c 'cat ~/.aws/llm-export/credentials.json'

With ``--remote``, the same directory is copied to the remote host.

:ref:`launch` then automatically selects the managed profile. It mounts only
:file:`~/.aws/llm-export` read-only, sets ``AWS_PROFILE=llm-export``, and points
``AWS_CONFIG_FILE`` at the managed config. (The precedence rules for when it
chooses something else are in :ref:`credentials-and-mounts`.)

Why this indirection instead of plain ``AWS_*`` environment variables?
Environment variables are fixed when the container starts and would go stale.
The AWS SDK has a `documented process credential provider
<https://docs.aws.amazon.com/sdkref/latest/guide/feature-process-credentials.html>`__
that requests credentials again when its cached ones near expiry. The managed
command is deliberately just ``cat`` so that this is fast. When
:ref:`refresh` rewrites the JSON, the directory mount makes the new contents
visible to an already-running container -- even a remote one -- without
recreating it. (Some agents cache credentials anyway; see
:ref:`ts-credentials-expired`.)

When an AWS profile is selected, :ref:`launch` removes direct access-key,
secret-key and session-token variables so stale environment credentials cannot
shadow the profile's provider.

Credential lifetimes
--------------------

The SSO session lasts for as long as the AWS account admins have configured. It
can be hours or days before you need to log in again. Within that window, the
AWS CLI/SDK on the local host can refresh the shorter-lived (typically 1-hour)
role credentials as needed.

The exported ``llm-export`` bundle, in contrast, is a snapshot: nothing inside
the container or on a remote host can renew it. Only rerunning :ref:`refresh`
replaces it, which is why remote sessions need a push about once an hour
(:ref:`refresh-remote-sessions`).

.. _aws-bearer-tokens:

Bearer tokens
-------------

Claude Code, Pi, and OMP normally use the AWS SDK with the managed
``llm-export`` profile, an explicitly selected profile, or explicit static
access keys. A Bedrock bearer token is a separate mechanism for clients that do
not use the SDK's profile chain. It is a single fixed string, usually placed in
``AWS_BEARER_TOKEN_BEDROCK``, and is not the managed profile. See
:ref:`bedrock-keys` for how to get one.

A token expires after at most 12 hours, or when the role session credentials of
its creator expire, whichever is sooner. Tools using the SDK refresh role
credentials automatically, but a bearer token is fixed at creation, so its
effective lifetime is that of the role session. For a role whose sessions last
an hour (such as ``AWSPowerUserAccess`` with default settings), the token lasts about
an hour. Raising that limit would require an AWS admin to lengthen the role's
session duration.

``awsAuthRefresh`` is not needed
--------------------------------

The `Claude Code on Amazon Bedrock
<https://code.claude.com/docs/en/amazon-bedrock>`__ docs describe adding
``"awsAuthRefresh": "aws sso login --profile myprofile"`` to your config. That
is only for running Claude Code *without* a container. Here, :ref:`refresh`
takes care of logging in on the host, because a login inside the container
cannot work (see :ref:`container-notes-login-model`).
