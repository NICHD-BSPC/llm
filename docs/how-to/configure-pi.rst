.. _config-pi:

Configure Pi
============

See :ref:`tutorial-bedrock-agent` for initial setup and :ref:`ref-config-pi`
for the files involved.

Use Bedrock
-----------

Set ``PI_USE_BEDROCK=1``. Pi uses the same AWS credentials as Claude Code (see
:ref:`config-aws-export`). :nih:`NIH-specific` When choosing Bedrock models,
use ones that start with ``us.``.

.. _pi-auth-reload:

Use ChatGPT Enterprise models
-----------------------------

To use OpenAI models in Pi via the ChatGPT Enterprise login, and avoid
restarting Pi if auth expires mid-session:

1. Copy the :file:`tools/reload-auth.ts` file from this repo into your
   :file:`~/.pi/agent/extensions` directory.
2. Restart Pi. When using :cmd:`/model`, models are available with the
   ``[openai-codex]`` tag.

See :ref:`login-pi-cache` for why this extension is needed. OMP does not use it;
see :ref:`config-omp`.

For more information, see `Pi settings <https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/settings.md>`__.
