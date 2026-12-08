.. _ai-disclosure:

Disclosure of AI use
====================

AI was used in multiple ways in this project. Every line was manually inspected.
The committing author is entirely responsible and accountable for the entirety
of their commits.

Claude Code, Codex, Pi, and OMP harnesses using Sonnet 4.6, Opus 4.6, Opus 4.7,
Opus 5.5, GPT 5.4, GPT 6 Sol, GPT 6.1 Sol, and GPT 6 Luna were used in the
following ways:

- Sketching out initial ideas for launch.py
- Converting an earlier functional based approach of launch.py to an object-oriented
  approach using a handwritten, intentionally-incomplete draft as a template
- Proposing documentation reorganization
- Cleaning up documentation: identifying repeated sections; consolidating where
  possible (including some AI-rewritten sections in the process), adding cross-links where appropriate
- Generating draft of the troubleshooting page (using the rest of the docs as input)
- Generating code that was then reviewed/fixed/edited by hand, line-by-line
- Initial drafts of GitHub Actions workflows, especially providing snippets for
  uploading to GitHub Container Registry with tagged images, and later
  refactoring of workflows into a single job.
- Iterating on ideas for how best to mount host files and dirs into the
  container without clobbering each other
- Code review, making suggestions, and applying those suggestions (which were
  then manually reviewed/fixed/edited).
- The ``run-diagnostics`` and ``container-diagnostics`` scripts (and the idea of
  running with ``script`` to get around TTY requirements) used in testing
- Drafting :file:`agentsview.py` and documentation which were then manually
  reviewed and edited. *All* agentsview tests were completely written by AI.
- Isolating the Codex daemon per container (pointing it at the image's CLI
  build), with its documentation and regression tests.
- Deciding on a mechanism for security scanning with Trivy, handling the CI
  updates needed to support the "gating" and exemption process.
- Rewiring the CI to handle moving tags periodically
