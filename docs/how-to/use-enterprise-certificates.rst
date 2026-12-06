.. _enterprise-certificates:

Use enterprise TLS certificates
===============================

Some networks intercept SSL/TLS traffic for security monitoring, which requires
trusting additional certificate authorities. Use this guide if containers fail
with certificate errors on such a network or VPN.

Symptoms
--------

The container cannot see certificates installed on the host, so connections
fail on a VPN or certain enterprise networks. Symptoms include ``apt`` output lines
starting with ``Ign:`` during image builds, and connection errors from agent
tools at runtime.

Pass your certificates to the container
---------------------------------------

Download your enterprise certificates as a PEM bundle.

:nih:`NIH-specific` Save the NIH DPKI certificate bundle (only reachable on
the NIH network):

.. code-block:: bash

   curl -fSsL -o ~/certs.pem http://nihdpkicrl.nih.gov/certdata/DPKI-2023-Intermediate-rekey-FullChainBase64.crt

Then either:

1. Set the environment variable in :file:`~/.bashrc`:

   .. code-block:: bash

      export LLM_DEVCONTAINER_CERTS=~/certs.pem

2. Or pass ``--certs`` to :cmd:`launch.py` for one-off use:

   .. code-block:: bash

      launch.py --certs ~/certs.pem codex

The environment variable is only read by :cmd:`launch.py`. To use the same
file during image builds, pass it explicitly with :cmd:`build.py --certs
~/certs.pem`; see :ref:`build-images`.

If you are still having connection issues after setting up certificates, see
:ref:`ts-ssl-tls` for more troubleshooting steps.

.. seealso::

   See :ref:`launchenv` for the environment variables that are set in the container
   when this mechanism is used.
