.. _config-pi:

Configure Pi
============

See :ref:`tutorial-bedrock-agent` for initial setup and :ref:`ref-config-pi`
for the files involved. To inspect the settings the container sees:

.. code-block:: bash

   launch.py shell

   # then, in the container
   cat ~/.pi/agent/settings.json
   ls ~/.pi/agent/extensions

Use Bedrock
-----------

Pi supports Amazon Bedrock through the standard AWS credential chain, using the
same managed credentials as Claude Code (see :ref:`config-aws-export`).
:cmd:`launch.py` looks for the ``PI_USE_BEDROCK=1`` env var, so you'd need at
least:

.. code-block:: bash

   export PI_USE_BEDROCK=1
   export AWS_REGION=us-east-1
   refresh.py
   launch.py pi

:nih:`NIH-specific` When choosing Bedrock models, use ones that start with
``us.``.

:cmd:`launch.py pi` passes all host ``PI_*`` variables into the container.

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

Updating Pi extensions
----------------------

If you use extensions with Pi, it may notify you that extensions can be
updated. Since, like all harnesses here, prefixing ``!!`` will run a bash
command without sending the output to the model, when already in the Pi
interface you can use this to update extensions, which will call out to bash to
run Pi:

.. code-block:: bash

  !! pi update --extensions
