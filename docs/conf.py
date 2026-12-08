from datetime import datetime

project = "LLM Tools"
author = ""
copyright = f"{datetime.now().year}"
import sys
from pathlib import Path
# The scripts in the repo root are imported by sphinx_argparse_cli.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
extensions = [
    "sphinx.ext.autodoc",
    "sphinx.ext.githubpages",
    "sphinx.ext.intersphinx",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx_design",
    "sphinx_reredirects",
    "sphinx_argparse_cli",
]

templates_path = ["_templates"]
exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]

html_theme = "furo"
html_static_path = ["_static"]
html_css_files = ["custom.css"]
html_title = "LLM containers"

html_theme_options = {
    "light_css_variables": {
        "color-brand-primary": "#005ea2",
        "color-brand-content": "#005ea2",
    },
    "dark_css_variables": {
        "color-brand-primary": "#7cc4fa",
        "color-brand-content": "#7cc4fa",
    },
}

rst_prolog = """
.. role:: nih
   :class: nih-badge

.. role:: cmd(code)
   :class: cmd-role
"""

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "boto3": ("https://boto3.amazonaws.com/v1/documentation/api/latest", None),
}

pygments_style = "default"

# Old page URLs -> new locations (paths are relative to the old page).
redirects = {
    "certificates": "how-to/use-enterprise-certificates.html",
    "bedrock-keys": "how-to/use-bedrock-bearer-token.html",
    "troubleshooting": "how-to/troubleshooting.html",
    "ai-disclosure": "about/ai-disclosure.html",
    # Most inbound links to the old tools page were about launch.py.
    "tools": "reference/launch.html",
    "running-containers": "explanation/why-containers.html",
    "aws-sso": "how-to/set-up-aws-sso.html",
    "config-files": "reference/config-files.html",
    "getting-started-codex": "tutorials/first-container.html",
    "getting-started-claude": "tutorials/bedrock-agent.html",
    "getting-started-pi": "tutorials/bedrock-agent.html",
    "tips": "explanation/working-with-agents.html",
    "developer": "how-to/developers/build-images.html",
    "CHANGELOG": "reference/changelog.html",
}
