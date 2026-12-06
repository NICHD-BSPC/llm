.. _run-containers-without-launch:

Run containers without ``launch.py``
====================================

You can use the containers outside the context of :ref:`launch` like
this to get a bash shell, from which you can start one of the agents:

.. code-block:: bash

   podman run --rm -it ghcr.io/nichd-bspc/llm

.. code-block:: bash

   singularity exec oras://ghcr.io/nichd-bspc/llm-sif:latest bash

.. warning::

   This will not mount the credentials properly.

   Singularity will **automatically mount your entire home directory** unless
   you use ``--no-home`` and will **expose all env vars** unless you also use
   ``--cleanenv``.

   Consider using the output of :cmd:`launch.py --dry-run shell` as a starting
   point for composing your own commands, since that shows all of the mounts
   and environment variable exports needed.
