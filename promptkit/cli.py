import argparse
import json
import sys
from pathlib import Path

from .checks import CheckError, check_response, load_catalog, validate_catalog
from .ollama import OllamaError, chat

DEFAULT_PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="promptkit",
        description="Validate small-model prompts or check them with local Ollama.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="list prompts in the pack")
    list_parser.add_argument("--prompts-dir", type=Path, default=DEFAULT_PROMPTS_DIR)

    validate_parser = subparsers.add_parser(
        "validate", help="check the prompt pack without contacting a model"
    )
    validate_parser.add_argument(
        "--prompts-dir", type=Path, default=DEFAULT_PROMPTS_DIR
    )

    test_parser = subparsers.add_parser(
        "test", help="run prompt checks against a local Ollama model"
    )
    test_parser.add_argument("--prompt", help="prompt ID; omit to test the full pack")
    test_parser.add_argument("--model", required=True, help="installed Ollama model name")
    test_parser.add_argument(
        "--base-url", default="http://localhost:11434", help="Ollama base URL"
    )
    test_parser.add_argument("--prompts-dir", type=Path, default=DEFAULT_PROMPTS_DIR)
    test_parser.add_argument("--timeout", type=float, default=120.0)
    return parser


def _read_pack(directory: Path) -> tuple[dict, list[str]]:
    catalog = load_catalog(directory)
    errors = validate_catalog(directory, catalog)
    if errors:
        raise CheckError("; ".join(errors))
    return catalog, sorted(catalog["prompts"])


def _list_prompts(directory: Path) -> int:
    catalog, prompt_ids = _read_pack(directory)
    for prompt_id in prompt_ids:
        spec = catalog["prompts"][prompt_id]
        print(f"{prompt_id} - {spec['description']}")
    return 0


def _validate(directory: Path) -> int:
    catalog, prompt_ids = _read_pack(directory)
    check_count = sum(len(catalog["prompts"][key]["checks"]) for key in prompt_ids)
    print(f"Validated {len(prompt_ids)} prompts and {check_count} checks.")
    return 0


def _test(
    directory: Path, prompt_id: str | None, model: str, base_url: str, timeout: float
) -> int:
    catalog, prompt_ids = _read_pack(directory)
    if prompt_id is not None:
        if prompt_id not in catalog["prompts"]:
            choices = ", ".join(prompt_ids)
            raise CheckError(f"unknown prompt {prompt_id!r}; available prompts: {choices}")
        prompt_ids = [prompt_id]

    passed = 0
    total = 0
    for selected_id in prompt_ids:
        spec = catalog["prompts"][selected_id]
        prompt_text = (directory / spec["file"]).read_text(encoding="utf-8")
        for index, case in enumerate(spec["checks"], start=1):
            total += 1
            response = chat(
                base_url=base_url,
                model=model,
                system_prompt=prompt_text,
                user_prompt=case["input"],
                timeout=timeout,
            )
            failures = check_response(response, case)
            if failures:
                details = "; ".join(failures)
                print(f"FAIL {selected_id} check {index}: {details}")
            else:
                passed += 1
                print(f"PASS {selected_id} check {index}")

    print(f"Passed {passed}/{total} checks for {model}.")
    return 0 if passed == total else 1


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "list":
            return _list_prompts(args.prompts_dir)
        if args.command == "validate":
            return _validate(args.prompts_dir)
        if args.timeout <= 0:
            raise CheckError("--timeout must be greater than zero")
        return _test(
            args.prompts_dir, args.prompt, args.model, args.base_url, args.timeout
        )
    except (
        CheckError,
        OllamaError,
        OSError,
        json.JSONDecodeError,
        UnicodeError,
    ) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
