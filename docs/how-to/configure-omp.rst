.. _config-omp:

Configure OMP
=============

See :ref:`ref-config-omp` for the files involved. Use the following commands to
inspect the effective settings and their location:

.. code-block:: bash

   launch.py shell

   # then, in the container
   omp config path
   omp config list

Use Bedrock
-----------

OMP supports Amazon Bedrock through the standard AWS credential chain, using
the same managed credentials as Claude Code (see :ref:`config-aws-export`).
:cmd:`launch.py` looks for the ``OMP_USE_BEDROCK=1`` env var, so you'd need at
least:

.. code-block:: bash

   export OMP_USE_BEDROCK=1
   export AWS_REGION=us-east-1
   refresh.py
   launch.py omp

:nih:`NIH-specific` When choosing Bedrock models, use ones that start with
``us.``.

:cmd:`launch.py omp` passes both ``OMP_*`` variables and OMP's compatible ``PI_*``
settings variables from the host.

Use ChatGPT Enterprise models
-----------------------------

OMP does not use the Pi auth-reload extension or :file:`~/.pi`. Instead, when
you run :cmd:`launch.py omp`, the access token from the host's
:file:`~/.codex/auth.json` is passed into the container as the
``OPENAI_CODEX_OAUTH_TOKEN`` environment variable (see
:ref:`credentials-and-mounts`). This is fixed for the lifetime of the
container, so if it expires mid-session, run :ref:`refresh` and restart
:cmd:`launch.py omp`.

See `OMP settings <https://github.com/can1357/oh-my-pi/blob/main/docs/settings.md>`__,
`OMP providers <https://github.com/can1357/oh-my-pi/blob/main/docs/providers.md>`__,
and `OMP model configuration <https://github.com/can1357/oh-my-pi/blob/main/docs/models.md>`__.
