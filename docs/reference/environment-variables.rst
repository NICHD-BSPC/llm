.. _environment-variables:

Environment variables
=====================

Environment variables you set on the host. For variables that
:cmd:`launch.py` sets *inside* the container, see :ref:`launchenv`.

.. _env-aws-profile:

``AWS_PROFILE``
---------------

Which profile to use depends on where you are. This is the canonical
description; other pages link here.

.. list-table:: Where should ``AWS_PROFILE`` be set?
   :header-rows: 1
   :widths: 22 28 50

   * - Where
     - ``AWS_PROFILE``
     - What to do
   * - Local machine (where you log in through a browser)
     - Your SSO source profile, for example
       ``AWSPowerUserAccess-00001``
     - Set it in your shell, **or** leave it unset and pass
       ``refresh.py --aws-profile PROFILE``. Never use ``llm-export`` as the
       source.
   * - Remote host
     - Leave unset
     - Run :cmd:`refresh.py --remote HOST` on the local machine. It copies the
       managed ``llm-export`` destination bundle to the remote host.
   * - Container (local or remote)
     - ``llm-export``, selected automatically by :cmd:`launch.py`
     - Do not set it yourself. Only use ``launch.py --env AWS_PROFILE=...``
       when intentionally overriding the managed profile.

Thus, a typical setup has ``AWS_PROFILE=AWSPowerUserAccess-00001`` on your
laptop, no ``AWS_PROFILE`` on the remote host, and an automatically selected
``AWS_PROFILE=llm-export`` inside the container.

The following diagram illustrates this behavior:

.. image:: /images/aws-profiles.excalidraw.png

For the underlying concepts, see :ref:`aws-credential-flow`. For how
:cmd:`launch.py` chooses between profile and static credentials, see
:ref:`credentials-and-mounts`.
