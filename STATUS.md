# Status

## Built

Created three copy-ready system prompts for small local models, a JSON catalog with six response checks, and a standard-library Python CLI for offline pack validation and Ollama-backed checks. Added documentation, an MIT license, and pytest coverage. The project is maintained by Asdale Dynamics, LLC.

## How to run

From this directory, run `python3 -m promptkit validate` to validate the pack and `python3 -m promptkit list` to see the prompts. With Ollama and a local model available, run `python3 -m promptkit test --model qwen2.5:3b` to execute all checks. Run offline tests with `python3 -m pytest -q`.

## Verification

- `python3 -m pytest -q`: 9 passed.
- `python3 -m compileall -q promptkit tests`: passed.
- `python3 -m promptkit validate`: validated 3 prompts and 6 checks.
- `python3 -m promptkit list`: listed all 3 prompts.
- Attempted a model-backed run with `granite4.2:3b`; the local Ollama API returned HTTP 404 saying the model was not found. The CLI reports this clearly, but model responses could not be verified in this environment.

## Known gaps

The response checks are intentionally simple phrase and word-count smoke tests; they do not measure truthfulness or guarantee consistent quality. A successful live model-backed run remains unverified because Ollama could not load the model reported by its local model listing.
