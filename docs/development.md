# Development

Use Python 3.12 on Linux with FFmpeg and FFprobe. Follow the [quickstart](quickstart.md) to create a checkout and virtual environment. Run the following from the repository root.

## Check a change

```bash
. .venv/bin/activate
python -m pip install ruff
ruff check .
ruff format --check .
bash deploy/test.sh
```

The script parses deployment shell scripts and dashboard JSON, compiles Python, runs pytest and checks JavaScript syntax when Node.js is available. The optional model case skips unless you supply a clip. See [Tests and benchmarks](testing.md) for its environment variables.

## Extend detection

Keep file actions in the engine. Return categories, timing, scores and an action from the pipeline. Add synthetic cases for the new detection, missed evidence, contradictory evidence and model failure. Assert that uncertain inputs preserve the file.

## Preview documentation

Clone the shared template alongside the project if you do not have it yet. Use a shell with the virtual environment active.

```bash
git clone https://github.com/willtheorangeguy/mkdocs.git ../mkdocs
python -m pip install -r ../mkdocs/shared/requirements-docs.txt
bash ../mkdocs/scripts/docs-serve.sh --build
```

Omit `--build` to serve the site locally. On Windows use `../mkdocs/scripts/docs-serve.ps1 -Build`. Keep generated assets out of the commit. Add each reader-facing page to `mkdocs.yml`.
