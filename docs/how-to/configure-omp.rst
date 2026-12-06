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

OMP supports Amazon Bedrock directly through the standard AWS credential chain.
:cmd:`launch.py` looks for the ``OMP_USE_BEDROCK=1`` env var, so you'd need at
least:

.. code-block:: bash

   export OMP_USE_BEDROCK=1
   export AWS_REGION=us-east-1
   refresh.py
   launch.py omp

``launch.py omp`` passes both ``OMP_*`` variables and OMP's compatible ``PI_*``
settings variables from the host.

See `OMP settings <https://github.com/can1357/oh-my-pi/blob/main/docs/settings.md>`__,
`OMP providers <https://github.com/can1357/oh-my-pi/blob/main/docs/providers.md>`__,
and `OMP model configuration <https://github.com/can1357/oh-my-pi/blob/main/docs/models.md>`__.
