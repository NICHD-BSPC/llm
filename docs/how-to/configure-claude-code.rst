.. _config-claude:

Configure Claude Code
=====================

Most of the configuration for Claude Code is in environment variables, which
was set up in :ref:`tutorial-bedrock-agent`, and the :ref:`AWS SSO setup
<set-up-aws-sso>`. See :ref:`ref-config-claude` for the files involved. You do
not need ``awsAuthRefresh`` in your config; see :ref:`aws-credential-flow`.

.. _claude-login:

Log in without Bedrock
----------------------

This section is for using Claude Code with a Claude account rather than AWS
Bedrock.

On macOS, Claude Code stores its login in the macOS Keychain, which a Linux
container cannot read. So even if :cmd:`claude` is logged in on your Mac, it
will be logged out in the container. There are two ways to log in:

**Log in once inside the container.** Run :cmd:`launch.py claude`, then type
:cmd:`/login`. Open the URL in a browser on your Mac, and paste the code back
into the container if asked. The login is saved to
:file:`~/.claude/.credentials.json`. Since :file:`~/.claude` is mounted from the
host, later containers use it too.

.. warning::

   :file:`~/.claude/.credentials.json` is a plaintext file on the host. Keep it
   private, and don't commit or share it.

**Use a long-lived token.** This needs a Claude subscription. On the Mac, run
:cmd:`claude setup-token`, then set the token it prints before launching:

.. code-block:: bash

   export CLAUDE_CODE_OAUTH_TOKEN=<token>
   launch.py claude

:cmd:`launch.py` passes this variable to the container through a private file,
so it is not visible in the container command.

.. note::

   :cmd:`launch.py` also passes ``ANTHROPIC_API_KEY`` to the container if it is
   set, and Claude Code may use it instead of your login. To launch without it:

   .. code-block:: bash

      env -u ANTHROPIC_API_KEY launch.py claude

Persist the model choice
------------------------

When you use the :cmd:`/model` command within Claude Code, it will save that
choice in :file:`~/.claude/settings.json` for persistence, after which that
file will look something like:

.. code-block:: json

  {
    "model": "opus"
  }

Protect paths within the project
--------------------------------

You can prevent the model from accessing paths within the current directory.
For example, to exclude the :file:`data` and :file:`env` directories from being
read in the current project (despite the current directory being mounted in the
container), you might include this in a :file:`.claude/settings.json` in the
current project:

.. code-block:: json

   {
     "permissions": {"deny": ["Read(./data)", "Read(./env)"]}
   }

This relies on Claude Code's own permission checks, which, during testing, do
not seem as robust as containerization. New versions come out frequently
though, so this may chenge. To make the directories actually unavailable inside
the container, use :cmd:`launch.py --mask data --mask env claude` instead (or
as well); see :ref:`mount-and-protect-files`.

In such cases, you should probably include the directories in a :file:`.gitignore`
file so that when Claude runs tools like ``ripgrep`` (``rg``) then it won't
look in there either.

Custom status line
------------------

If you copy the :file:`tools/claude-status.sh` file from this repo to your
:file:`~/.claude` directory, you can add the following block to
:file:`~/.claude/settings.json` to get a custom status line. Keep in mind that
this is running arbitrary bash, so be careful what you run this way:

.. code-block:: json

  {
    "statusLine": {
      "type": "command",
      "command": "~/.claude/claude-status.sh"
    }
  }

Which looks like this, where:

- P: percentage of context window
- I: input tokens
- O: output tokens
- R: cache read tokens
- W: cache write tokens

.. image:: /images/claude-status.png

See that :file:`claude-status.sh` file for tips on how to modify.

See `Claude Code Settings <https://code.claude.com/docs/en/settings>`__ for more.

