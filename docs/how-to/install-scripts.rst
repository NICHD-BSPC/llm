.. _getscripts:

Install the scripts
===================

You will need:

- :file:`launch.py` and :file:`refresh.py` on the local machine.
- :file:`launch.py` on the remote machine.
- Optionally, :file:`agentsview.py` on the local machine if you want to use :ref:`agentsview`.

Step 1. Download the scripts
----------------------------

There are two main ways of getting them:

- **Recommended method:** Clone the repo, say to your home directory. This is
  recommended because you can always run :cmd:`git pull origin main` to update
  the scripts.

  .. code-block:: bash

     git clone https://github.com/nichd-bspc/llm ~/llm

- **Alternate method:** You can manually download them, say to a :file:`~/bin` directory.

  .. code-block:: bash

     # on local machine
     curl -fSsL -o ~/bin/launch.py https://raw.githubusercontent.com/nichd-bspc/llm/main/launch.py
     curl -fSsL -o ~/bin/refresh.py https://raw.githubusercontent.com/nichd-bspc/llm/main/refresh.py
     curl -fSsL -o ~/bin/agentsview.py https://raw.githubusercontent.com/nichd-bspc/llm/main/agentsview.py
     chmod +x ~/bin/launch.py ~/bin/refresh.py ~/bin/agentsview.py

     # on remote we only need launch.py
     curl -fSsL -o ~/bin/launch.py https://raw.githubusercontent.com/nichd-bspc/llm/main/launch.py
     chmod +x ~/bin/launch.py

Step 2. Add to PATH
-------------------

Then either call them directly with the full path name, or add them to your
``PATH``. For example, if you cloned the repo to your home directory, you would
add this to your :file:`~/.bashrc` (or wherever you set your ``$PATH``
variable):

.. code-block:: bash

   export PATH="$PATH:$HOME/llm"

.. note::

   See `Julia Evans' excellent writeup
   <https://jvns.ca/blog/2025/02/13/how-to-add-a-directory-to-your-path/>`__ on
   ``$PATH`` and adding to it if you're unfamiliar with the concept.

.. tip::

   You know it's working if you open a new terminal and can run :cmd:`launch.py
   -h` and/or :cmd:`refresh.py -h` to see the help.
