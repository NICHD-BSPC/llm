.. _container-notes-login-model:

Login model
===========

This section explains why :ref:`refresh` exists.

In browser-based single sign-on flows like those used here, the browser must be
able to redirect to a specific localhost port that a tool is listening on in
order for the tool to detect that login was successful and then save a local
file to persist that information. For example:

- For Codex, :cmd:`codex login` opens a browser to
  ``https://auth.openai.com/log-in``, then waits for a localhost redirect to
  a specific port and when it receives it, saves credentials to
  :file:`~/.codex/auth.json`
- For Bedrock agents (Claude Code, Pi, OMP), :cmd:`aws sso login` opens a browser to the configured page
  (your SSO start URL), then waits for
  a localhost redirect to a specific port and when it receives it, saves
  credentials under :file:`~/.aws/sso`

This does not work cleanly inside a container. The container does not have a
GUI (and therefore no browser). If you paste the login URL into a browser
running on the host, the browser redirects to the *host's* localhost rather
than the *container's* localhost. So the callback never reaches Codex inside the
isolated container. . . and it waits indefinitely.

The same issue exists on remote systems. If you run :cmd:`codex login` on
a remote system, it helpfully prints a URL to visit. If you paste that into
a local browser and log in, the website redirects to your *local* machine. But
Codex is still listening inside the container on the *remote* machine. The
redirect never reaches the remote, let alone inside the container on the
remote, so login cannot complete there either.

Port forwarding and tunneling can work around this, but it gets awkward. And
even a container that *could* log in would not help every agent: Pi, for
example, reads its credentials once at startup, so a mid-session refresh inside
the container would still need a restart. Copying the relevant credential files
from a host that can log in is simpler.

:ref:`refresh` automates this. Locally, it refreshes Codex OAuth tokens directly
and exports current AWS credentials, falling back to :cmd:`codex login` or
:cmd:`aws sso login` when needed. It knows what files need to be transported to
the remote host (see :ref:`config-files` for these) and takes care of the
:cmd:`rsync` commands for that as well.

For AWS/Bedrock specifically, :ref:`refresh` does not copy the
:file:`~/.aws/sso` token cache to the remote. Instead it creates and syncs the
:file:`~/.aws/llm-export` managed bundle, containing only the managed profile
config and current short-lived role credentials. See :ref:`config-aws-export`
for how that mechanism works.

Because the remote runs entirely off these exported credentials, it cannot
renew them itself; see :ref:`refresh-remote-sessions`.

Note that this mechanism of copying credentials to other systems is also one of
the approaches suggested in the `Codex auth documentation
<https://developers.openai.com/codex/auth#fallback-authenticate-locally-and-copy-your-auth-cache>`_.

Logging in to Claude Code with a Claude account, rather than Bedrock, is an
exception. It lets you paste a code from the browser instead of relying on the
redirect, so you can log in from inside the container. :ref:`refresh` does not
handle this login; see :ref:`claude-login`.

To refresh while a container is running, see :ref:`refresh-credentials`.

.. _login-codex-auth-json:

Codex login and :file:`auth.json`
---------------------------------

Choosing "Sign in with ChatGPT" opens your web browser to a specific website.
Logging in through the website triggers a redirect back to your computer, which
the listening Codex sees. It takes the payload from that redirect and creates
(or updates) the file :file:`~/.codex/auth.json`.

This file contains your credentials. We transport it into containers and to
remote hosts to authenticate Codex instances running there. Treat it like
a password, because it allows Codex to authenticate as you. See the `official
Codex documentation on auth.json
<https://developers.openai.com/codex/auth#fallback-authenticate-locally-and-copy-your-auth-cache>`__
for more.

.. _login-remote-transfer:

Moving credentials to a remote host
-----------------------------------

When you run :cmd:`refresh.py --remote HOST`, the default ``--kind all`` prepares
credentials for both OpenAI and AWS/Bedrock:

- For Codex, :ref:`refresh` checks the access token in
  :file:`~/.codex/auth.json`. If it expires within one day, the script refreshes
  it directly through the OAuth endpoint, without invoking Codex. A native
  Codex installation is needed only for :cmd:`codex login`: when the refresh
  token is missing or the refresh request is rejected with HTTP 400, 401, or
  403.
- For Pi's OpenAI access, it converts those Codex credentials into
  :file:`~/.pi/agent/auth.json`, preserving existing credentials in that file
  for other providers.
- For AWS/Bedrock, it exports current AWS role credentials into the managed
  :file:`~/.aws/llm-export` bundle, running :cmd:`aws sso login` if needed.
  This bundle supports Claude Code, Pi, and OMP when configured for Bedrock.
- It then uses rsync to transport the selected credential files to the remote
  system. Use ``--kind codex``, ``--kind pi``, or ``--kind claude`` to limit
  which credentials are prepared and transferred; see :ref:`config-files`.

On a remote Linux host, :cmd:`launch.py` uses Singularity. It downloads the
selected agent's image, disables Singularity's default behavior of mounting
your *entire* home directory, and mounts the relevant credential paths into the
container. For example, :cmd:`launch.py codex` mounts :file:`~/.codex`, while
Pi uses :file:`~/.pi/agent/auth.json` for OpenAI access and Bedrock agents use
the managed AWS bundle. The launcher is needed on the remote as well, which
is why you download it there.

.. _login-pi-cache:

Why Pi needs an auth-reload extension
-------------------------------------

When you run :ref:`refresh`, it converts the Codex-generated
:file:`~/.codex/auth.json` into a format Pi can use and saves it as
:file:`~/.pi/agent/auth.json`, which gets mounted into the container.

Unlike Codex, Pi reads this file once at startup and does not read it again. If
your auth expires mid-session, there would be no way of refreshing it. The
:file:`reload-auth.ts` extension (see :ref:`pi-auth-reload`) hooks into the
``before_agent_start`` and ``turn_start`` events, checks whether the file has
been modified, and if so reads in the contents to refresh the auth.

OMP does not use that extension or :file:`~/.pi`; see :ref:`config-omp`.
