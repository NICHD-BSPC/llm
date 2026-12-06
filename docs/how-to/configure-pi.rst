.. _config-pi:

Configure Pi
============

See :doc:`/getting-started-pi` for initial setup and :ref:`ref-config-pi` for
the files involved.

To enable Bedrock, set ``PI_USE_BEDROCK=1``. Pi uses the same AWS credentials
as Claude Code (see :ref:`config-aws-export`).

To have Pi pick up refreshed ChatGPT Enterprise credentials without
restarting, install the :ref:`auth-reload <pi-auth-reload>` extension.

For more information, see `Pi settings <https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/settings.md>`__.
