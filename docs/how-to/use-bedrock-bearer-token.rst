.. _bedrock-keys:

Use a Bedrock bearer token
==========================

Get a Bedrock bearer token for clients that don't use the AWS SDK profile
chain. The token is short-lived; see :ref:`aws-bearer-tokens` for how long and
why. Claude Code, Pi, and OMP don't need it in the normal setup.

Prerequisites
-------------

- AWS SSO is set up; see :ref:`set-up-aws-sso`.
- You have successfully authenticated with :cmd:`aws sso login`.
- The ``aws-bedrock-token-generator`` Python package is available in the same
  Python environment from which you are calling :cmd:`refresh.py` (e.g., with
  :cmd:`pip install aws-bedrock-token-generator`).

Get a token
-----------

:ref:`refresh` requests a 12-hour token and reports the actual maximum duration
based on the current AWS SSO credential expiry. Put it in
``AWS_BEARER_TOKEN_BEDROCK``:

.. code-block:: bash

   eval "$(refresh.py --bedrock-export)"

Treat the token as a secret: don't enable shell tracing, paste it into logs, or
include it literally in a saved command. If you pass it to :cmd:`launch.py`
with ``--env``, it is handled like other secrets; see
:ref:`launch-sensitive-values`.

On a remote machine, copy the token and export it there by hand;
:cmd:`refresh.py` doesn't push it.

.. tip::

   You know it is working when the following command returns successful JSON in
   response to the prompt ``Say hi``:

   .. code-block:: bash

      curl -sS -X POST \
      "https://bedrock-runtime.us-east-1.amazonaws.com/model/us.anthropic.claude-haiku-4-5-20251001-v1:0/converse" \
      -H "Content-Type: application/json" \
      -H "Authorization: Bearer $AWS_BEARER_TOKEN_BEDROCK" \
      -d '{"messages":[{"role":"user","content":[{"text":"Say hi"}]}]}' | jq .
