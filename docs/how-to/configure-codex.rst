.. _config-codex:

Configure Codex
===============

See :ref:`startcodex` for initial setup and :ref:`ref-config-codex` for the
files involved.

:ref:`launch` automatically adds ``--sandbox danger-full-access`` when it runs
Codex in a container, because the container replaces Codex's own sandbox (see
:ref:`why-containers`, and the `Codex docs on dev containers
<https://learn.chatgpt.com/docs/agent-approvals-security?surface=cli#run-codex-in-dev-containers>`__).

Don't add ``--sandbox danger-full-access`` to your config file, in case you
also run Codex natively.

Here is an example :file:`~/.codex/config.toml` to use.

.. code-block:: toml

   # Model names change frequently; use /model in Codex to see what's available.
   model = "gpt-6.1-sol"
   model_reasoning_effort = "medium"
   analytics.enabled = false

   # Shows detailed model reasoning.
   # Change to "concise" if this is too much.
   model_reasoning_summary = "detailed"

   # Updates are managed through the container
   check_for_update_on_startup = false

   # Lets you keep an eye on token usage
   [tui]
   status_line = ["model-with-reasoning", "current-dir", "used-tokens", "total-input-tokens", "total-output-tokens"]

See `Codex config basics <https://developers.openai.com/codex/config-basic>`__ for more.
