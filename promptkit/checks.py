import json
from pathlib import Path
from typing import Any


class CheckError(Exception):
    """Raised when a prompt pack cannot be loaded or validated."""


def load_catalog(directory: Path) -> dict[str, Any]:
    path = directory / "catalog.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise CheckError(f"catalog not found: {path}") from error
    if not isinstance(data, dict):
        raise CheckError("catalog must be a JSON object")
    prompts = data.get("prompts")
    if not isinstance(prompts, dict) or not prompts:
        raise CheckError("catalog must contain a non-empty 'prompts' object")
    return data


def validate_catalog(directory: Path, catalog: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    prompts = catalog.get("prompts")
    if not isinstance(prompts, dict) or not prompts:
        return ["catalog must contain a non-empty 'prompts' object"]

    for prompt_id, spec in prompts.items():
        if not isinstance(prompt_id, str) or not prompt_id.strip():
            errors.append("prompt IDs must be non-empty strings")
            continue
        if not isinstance(spec, dict):
            errors.append(f"{prompt_id}: prompt definition must be an object")
            continue
        filename = spec.get("file")
        if not isinstance(filename, str) or not filename.endswith(".txt"):
            errors.append(f"{prompt_id}: 'file' must name a .txt prompt file")
            continue
        relative_path = Path(filename)
        if relative_path.is_absolute() or ".." in relative_path.parts:
            errors.append(f"{prompt_id}: prompt file must stay inside the prompt folder")
            continue
        prompt_path = directory / relative_path
        try:
            prompt_text = prompt_path.read_text(encoding="utf-8").strip()
        except (FileNotFoundError, IsADirectoryError, UnicodeError) as error:
            errors.append(f"{prompt_id}: cannot read {filename}: {error}")
            continue
        if len(prompt_text) < 50:
            errors.append(f"{prompt_id}: prompt must contain at least 50 characters")
        if len(prompt_text) > 5000:
            errors.append(f"{prompt_id}: prompt exceeds the 5000-character small-model limit")
        description = spec.get("description")
        if not isinstance(description, str) or not description.strip():
            errors.append(f"{prompt_id}: description must be a non-empty string")
        checks = spec.get("checks")
        if not isinstance(checks, list) or not checks:
            errors.append(f"{prompt_id}: at least one check is required")
            continue
        for index, case in enumerate(checks, start=1):
            errors.extend(_validate_case(prompt_id, index, case))
    return errors


def _validate_case(prompt_id: str, index: int, case: Any) -> list[str]:
    prefix = f"{prompt_id}: check {index}"
    if not isinstance(case, dict):
        return [f"{prefix} must be an object"]
    errors: list[str] = []
    user_input = case.get("input")
    if not isinstance(user_input, str) or not user_input.strip():
        errors.append(f"{prefix} needs a non-empty input")
    for key in ("must_include", "must_not_include"):
        values = case.get(key, [])
        if not isinstance(values, list) or any(
            not isinstance(value, str) or not value.strip() for value in values
        ):
            errors.append(f"{prefix} '{key}' must be a list of non-empty strings")
    max_words = case.get("max_words")
    if max_words is not None and (
        isinstance(max_words, bool) or not isinstance(max_words, int) or max_words < 1
    ):
        errors.append(f"{prefix} 'max_words' must be a positive integer")
    if not case.get("must_include") and not case.get("must_not_include") and max_words is None:
        errors.append(f"{prefix} needs at least one response requirement")
    return errors


def check_response(response: str, case: dict[str, Any]) -> list[str]:
    normalized = response.casefold()
    failures: list[str] = []
    for phrase in case.get("must_include", []):
        if phrase.casefold() not in normalized:
            failures.append(f"missing required text {phrase!r}")
    for phrase in case.get("must_not_include", []):
        if phrase.casefold() in normalized:
            failures.append(f"contains disallowed text {phrase!r}")
    max_words = case.get("max_words")
    if max_words is not None and len(response.split()) > max_words:
        failures.append(f"exceeds the {max_words}-word limit")
    return failures
