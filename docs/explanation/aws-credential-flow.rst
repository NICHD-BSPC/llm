.. _aws-credential-flow:

How AWS credentials reach the container
=======================================

Why AWS SSO?
------------

AWS SSO is required for using Amazon Bedrock models, for example with Claude
Code, Pi, and OMP. If you are only using Codex, you do not need this.

Setting up AWS SSO allows any tool using the AWS SDK to authenticate as well.
That gives you lots of flexibility to use many parts of AWS, not just limited
to LLM usage.

The "managed profile", ``llm-export``, is a minimal profile that gives the
running container only *short-lived* role credentials (typically valid for
about an hour), mounted read-only. Your SSO login, the SSO token cache, and any
other AWS profiles stay on the host. Note that these short-lived credentials
still carry the full permissions of your role (e.g., PowerUser) until they
expire -- they are not restricted to Bedrock.

It is possible to use Azure Foundry or Google Vertex AI hosted models in
a similar fashion, as well as Azure or Google Cloud Platform instead of AWS,
but that is not documented here yet.

Overview
--------

Once you set up an SSO profile, :ref:`refresh` will use that to get temporary
credentials from AWS. It will export those credentials into a JSON file,
which is mounted by :ref:`launch` into a running container. If you use
``refresh.py --remote <hostname>``, then this JSON will get pushed to the
remote as well. Inside a running container, the AWS profile is set to the
special ``llm-export`` profile. That special profile knows that it needs to
read the JSON file with credentials. The AWS SDK re-reads it whenever its
cached credentials are near expiry (see :ref:`config-aws-export`).

In other words:

- :cmd:`refresh.py`:

  - runs the AWS CLI to get temporary credentials
  - stores them in a JSON file

- :cmd:`launch.py`:

  - mounts that JSON into the container
  - uses a profile inside the container that reads the JSON

Run :cmd:`refresh.py` on the host again, and the container (even a remote one)
will pick up the new JSON.

Source and managed profiles
---------------------------

Your SSO profile is the *source* from which :cmd:`refresh.py` obtains
credentials. This SSO profile is set up below in the account provisioning. Once
that is set up, :cmd:`refresh.py` uses it to automatically create a *managed
profile*, here called ``llm-export``. This managed profile is only used by
:cmd:`launch.py` and :cmd:`refresh.py`.

See :ref:`env-aws-profile` for where each profile is set, and the diagram there.

Why credentials are exported
----------------------------

Credentials are exported by :ref:`refresh` rather than handled inside the container because:

- a remote machine over ssh can't open a browser for authentication
- token refreshes often can't reach back into the container without exposing
  additional ports
- even if we put the whole AWS config dir in the container, *Pi caches
  credentials at load time*. That means if the auth token expires mid-session,
  the only way to re-auth would be to quit and then restart Pi, which is
  disruptive.

.. _config-aws-export:

How Bedrock credentials reach the container
-------------------------------------------

The AWS SDK running *inside* a container cannot perform an SSO login, because that
requires a browser and a localhost redirect. Such redirects to localhost do not
work in a container, nor on a remote host. Remember, we're purposefully
isolating things with containers; see :ref:`container-notes-login-model` for
more.

Since the container cannot refresh SSO credentials on its own, it needs to
access credentials that have already been handled by the local host.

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

:ref:`launch` automatically selects managed credentials (the ``llm-export``
profile). It mounts only :file:`~/.aws/llm-export` read-only, sets
``AWS_PROFILE=llm-export``, and points ``AWS_CONFIG_FILE`` at the managed
config.

Why this indirection instead of plain ``AWS_*`` environment variables?

Environment variables are fixed when the container starts and would go stale.
The AWS SDK has a `documented process credential provider
<https://docs.aws.amazon.com/sdkref/latest/guide/feature-process-credentials.html>`__
that can request credentials again when its cached credentials need refreshing.
The managed command is deliberately just ``cat`` so that this refresh is fast.

When :ref:`refresh` updates
:file:`~/.aws/llm-export/credentials.json`, the directory mount makes the new
contents available without recreating the container. SDKs and agents may cache
credentials until their normal refresh point, however. Retry the request after running :ref:`refresh`; if the agent
continues to retain expired credentials, restart the agent process inside the
container. See :ref:`ts-credentials-expired`.

When an AWS profile is selected, :ref:`launch` removes direct access-key,
secret-key and session-token variables so stale environment credentials cannot
shadow the profile's provider. See :ref:`credentials-and-mounts` for the
precedence rules.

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

Credential lifetimes
--------------------

The SSO session lasts for as long as the AWS account admins have configured. It
can be hours or days before you need to log in again. Within that window, the
AWS CLI/SDK on the local host can refresh the shorter-lived (typically 1-hour)
role credentials as needed. The exported ``llm-export`` bundle is a snapshot;
rerun :ref:`refresh` to replace it.

Automatic refreshing of the short-lived credentials only works on the local
machine; see :ref:`container-notes-login-model` for why. If you work on a
remote machine you must push fresh credentials about once an hour; see
:ref:`refresh-remote-sessions`.

``awsAuthRefresh`` is not needed
--------------------------------

The `Claude Code on Amazon Bedrock
<https://code.claude.com/docs/en/amazon-bedrock>`__ docs describe adding
``"awsAuthRefresh": "aws sso login --profile myprofile"`` to your config. That
is only for running Claude Code *without* a container. Here, :ref:`refresh`
takes care of logging in on the host, because a login inside the container
cannot work (see :ref:`container-notes-login-model`).
