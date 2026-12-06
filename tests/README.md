# Tests

> WARNING: the vast majority of these tests have been written by LLMs. They are
> retained here as a sort of history of changes for future models runs and to
> prevent regressions during development.
>
> Even if tests pass, don't assume everything is working.
>
> They have proved useful during development, so I think the benefit of keeping
> the tests outweighs the risks of false positive passes.

Run the unit tests with:

```bash
python -m pip install PyYAML
python -m unittest discover -s tests
```

Claude Code and Codex require login, so CI does not run them interactively. Instead, it runs `run-diagnostics.sh` in shell mode inside each container backend to check credential mounts, write access, and tool availability.

Interactively, the same script can be run inside the container using Claude Code or Codex to run it and report on the output. This tests the login behavior of the models and ensures that the additional command needed to run the models is not adversely affecting behavior.

```bash
tests/run-diagnostics.sh shell podman
```

```bash
tests/run-diagnostics.sh shell singularity
```

For Claude or shell Bedrock diagnostics, enable Bedrock in the host environment
or pass `-e CLAUDE_CODE_USE_BEDROCK=1`. AWS settings should come from the
host environment or from explicit `-e AWS_PROFILE=...` and
`-e AWS_REGION=...` overrides.
