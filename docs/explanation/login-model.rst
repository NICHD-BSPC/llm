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
- For Claude, :cmd:`aws sso login` opens a browser to the configured page
  (e.g., :nih:`NIH-specific` ``https://nih.awsapps.com/start``), then waits for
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

Port forwarding and tunneling can work around this, but it gets awkward.
Copying the relevant credential files is simpler.

:ref:`refresh` automates this. Locally, it is just running :cmd:`codex login`
and :cmd:`aws sso login` (but only if you're not already logged in). It knows
what files need to be transported to the remote host (see :doc:`/config-files`
for these) and takes care of the ``rsync`` commands for that as well.

For AWS/Bedrock specifically, :ref:`refresh` does not copy the
:file:`~/.aws/sso` token cache to the remote. Instead it creates and syncs the
:file:`~/.aws/llm-export` managed bundle, containing only the managed profile
config and current short-lived role credentials. See :ref:`config-aws-export`
for how that mechanism works.

Because the remote runs entirely off these exported credentials and cannot
refresh them independently, they expire on the usual STS schedule (typically ~1
hour) and you must re-run :ref:`refresh` to push fresh ones; see the warning in
:doc:`/aws-sso`.

Note that this mechanism of copying credentials to other systems is also one of
the approaches suggested in the `Codex auth documentation
<https://developers.openai.com/codex/auth#fallback-authenticate-locally-and-copy-your-auth-cache>`_.

To refresh while a container is running, see :ref:`refresh-credentials`.
