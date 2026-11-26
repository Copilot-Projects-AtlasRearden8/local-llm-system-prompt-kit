# Local Small-Model Prompt Kit

Local-first system prompts for small Ollama models, with a Python command-line validator that checks the prompt collection offline and can run behavior checks against a model on your machine.

Maintained by Asdale Dynamics, LLC.

## What is included

Three copy-ready system prompts focus on common learning and writing tasks:

- `prompts/plain-english.txt` explains unfamiliar topics in everyday language.
- `prompts/step-by-step.txt` turns a practical task into a short, ordered checklist.
- `prompts/short-summary.txt` summarizes supplied text without adding outside facts.

Each prompt has example checks in `prompts/catalog.json`. The offline validator checks the catalog, prompt files, and check definitions. The model runner sends those checks to Ollama's local `/api/chat` endpoint and evaluates simple, visible requirements such as required phrases and maximum word counts. These checks are useful smoke tests, not a guarantee of factual accuracy or overall quality.

## Requirements

- Python 3.11 or newer
- Ollama for model-backed checks
- A locally available 3B-8B instruct model, such as `qwen2.5:3b` or `llama3.2:3b`

The CLI and test suite use only the Python standard library. No API key, account, or cloud service is needed. The pytest suite runs offline.

## Usage

Run commands from this folder. Validate the pack without starting Ollama:

```bash
python3 -m promptkit validate
python3 -m promptkit list
```

Pull a small model once, then run its prompt checks locally:

```bash
ollama pull qwen2.5:3b
python3 -m promptkit test --prompt plain-english --model qwen2.5:3b
```

Run every prompt check or point the CLI at a different local Ollama address:

```bash
python3 -m promptkit test --model qwen2.5:3b
python3 -m promptkit test --prompt short-summary --model llama3.2:3b --base-url http://127.0.0.1:11434
```

The runner reports each check as `PASS` or `FAIL` and exits nonzero if any check fails. It does not download models automatically.

## Using a prompt

Open a `.txt` file in `prompts/` and paste its contents into the system-prompt field of your local chat application. To make your own pack, copy the folder, add a plain-text prompt, and add its filename, description, and checks to `catalog.json`. Check definitions support `must_include`, `must_not_include`, and `max_words`; all listed requirements must pass.

## Tests

```bash
python3 -m pytest -q
```

Tests use a mocked Ollama response, so they do not need a running model or network access.

## License

MIT. See [LICENSE](LICENSE).
