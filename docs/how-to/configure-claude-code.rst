.. _config-claude:

Configure Claude Code
=====================

Most of the configuration for Claude Code is in environment variables, which
was set up in :ref:`tutorial-bedrock-agent`, and the :ref:`AWS SSO setup
<set-up-aws-sso>`. See :ref:`ref-config-claude` for the files involved. You do
not need ``awsAuthRefresh`` in your config; see :ref:`aws-credential-flow`.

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

