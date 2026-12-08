LLM containers
==============

Run command-line LLM agents with enterprise authentication running in isolated
containers (see :ref:`why-containers`):

.. code-block:: bash

   refresh.py        # refresh credentials if needed
   launch.py codex   # run Codex in a container

Or instead of ``codex``, use ``claude``, ``pi``, or ``omp``.

Choose what the agent can see and change: make directories read-only or hide
them behind empty directories inside the container.

.. code-block:: bash

   # --ro:   agent can read data/ dir, but cannot modify it
   # --mask: agent sees an empty directory in place of proj/secrets
   launch.py --ro data/ --mask proj/secrets codex

See :ref:`mount-and-protect-files` for more control over the container's files.

Supported agents
----------------

.. warning::

   Ensure you are using these tools in a manner approved for your environment.

.. list-table::
   :header-rows: 1
   :widths: 20 35 45

   * - Agent harness
     - Model hosting
     - Authentication
   * - `Codex CLI <https://developers.openai.com/codex/cli>`__
     - OpenAI or `Amazon Bedrock <https://aws.amazon.com/bedrock/>`__
     - ChatGPT sign-in (`Enterprise workspace <https://openai.com/chatgpt/enterprise/>`__)
       or `AWS IAM Identity Center (AWS SSO) <https://aws.amazon.com/iam/identity-center/>`__
   * - `Claude Code CLI <https://code.claude.com/docs/en/overview>`__
     - Amazon Bedrock
     - AWS IAM Identity Center (AWS SSO)
   * - `Pi coding agent <https://github.com/earendil-works/pi/tree/main/packages/coding-agent>`__
     - OpenAI or Amazon Bedrock
     - ChatGPT sign-in (Enterprise workspace)
       or AWS IAM Identity Center (AWS SSO)
   * - `OMP <https://github.com/can1357/oh-my-pi>`__
     - OpenAI or Amazon Bedrock
     - ChatGPT sign-in (Enterprise workspace)
       or AWS IAM Identity Center (AWS SSO)

Run locally on macOS with Podman or on Linux HPC systems with Singularity;
see :ref:`container-runtimes`.


Contents
--------

**New here?** Start with :ref:`startcodex`.

.. grid:: 1 2 2 2
   :gutter: 3

   .. grid-item-card:: Tutorials
      :link: tutorials/index
      :link-type: doc

      Step-by-step lessons, from your first containerized agent to Bedrock
      and remote hosts.

   .. grid-item-card:: How-to guides
      :link: how-to/index
      :link-type: doc

      Recipes for specific tasks: refreshing credentials, mounting files,
      configuring an agent, troubleshooting.

   .. grid-item-card:: Reference
      :link: reference/index
      :link-type: doc

      Every option of the scripts, the files they use, the environment
      variables and image tags.

   .. grid-item-card:: Explanation
      :link: explanation/index
      :link-type: doc

      Why containers, how login and AWS credentials work, and what the
      isolation does and doesn't cover.


**See** https://github.com/nichd-bspc/llm **for code.**

.. note::

   While most of this documentation applies to any type of system, there are
   some NIH-specific components that are indicated by :nih:`NIH-specific`.


.. toctree::
   :maxdepth: 2
   :hidden:

   tutorials/index
   how-to/index
   reference/index
   explanation/index
   about/index
