import io
import json
from pathlib import Path

import pytest

from promptkit.checks import check_response, validate_catalog
from promptkit.cli import main
from promptkit.ollama import OllamaError, chat


def test_pack_validates_offline(capsys):
    assert main(["validate"]) == 0
    assert "Validated 3 prompts and 6 checks." in capsys.readouterr().out


def test_list_outputs_each_prompt(capsys):
    assert main(["list"]) == 0
    output = capsys.readouterr().out
    assert "plain-english" in output
    assert "step-by-step" in output
    assert "short-summary" in output


def test_check_response_reports_each_failed_requirement():
    failures = check_response(
        "A short answer without the requested term. Extra words make this too long.",
        {"must_include": ["example"], "must_not_include": ["short answer"], "max_words": 5},
    )
    assert failures == [
        "missing required text 'example'",
        "contains disallowed text 'short answer'",
        "exceeds the 5-word limit",
    ]


def test_validator_rejects_prompt_paths_outside_pack(tmp_path: Path):
    (tmp_path / "prompt.txt").write_text("A sufficiently long prompt " * 3, encoding="utf-8")
    catalog = {
        "prompts": {
            "escape": {
                "file": "../outside.txt",
                "description": "Path traversal is rejected.",
                "checks": [{"input": "Try it.", "must_include": ["yes"]}],
            }
        }
    }
    assert any("must stay inside" in error for error in validate_catalog(tmp_path, catalog))


def test_unknown_prompt_fails_with_available_choices(capsys):
    assert main(["test", "--model", "local-model", "--prompt", "missing"]) == 2
    assert "available prompts: plain-english, short-summary, step-by-step" in capsys.readouterr().err


def test_model_test_runs_all_cases_for_selected_prompt(monkeypatch, capsys):
    seen = []

    def fake_chat(base_url, model, system_prompt, user_prompt, timeout):
        seen.append((base_url, model, user_prompt, timeout))
        if "password manager" in user_prompt:
            return "A password manager stores your passwords securely."
        return "An API lets programs communicate. For example, one can request information."

    monkeypatch.setattr("promptkit.cli.chat", fake_chat)
    assert main(
        ["test", "--prompt", "plain-english", "--model", "small-model"]
    ) == 0
    output = capsys.readouterr().out
    assert "PASS plain-english check 1" in output
    assert "Passed 2/2 checks for small-model." in output
    assert len(seen) == 2
    assert all(call[1] == "small-model" for call in seen)


def test_ollama_chat_sends_non_streaming_local_request(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def read(self):
            return json.dumps({"message": {"content": "A useful example."}}).encode()

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["payload"] = json.loads(request.data)
        captured["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setattr("promptkit.ollama.urlopen", fake_urlopen)
    answer = chat(
        "http://localhost:11434/",
        "small-model",
        "Explain clearly.",
        "What is a tool?",
        timeout=30,
    )

    assert answer == "A useful example."
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["payload"]["stream"] is False
    assert captured["payload"]["model"] == "small-model"
    assert captured["payload"]["messages"][0]["role"] == "system"
    assert captured["timeout"] == 30


def test_ollama_http_error_includes_server_message(monkeypatch):
    from urllib.error import HTTPError

    def failing_urlopen(_request, timeout):
        raise HTTPError(
            "http://localhost:11434/api/chat",
            404,
            "Not Found",
            hdrs=None,
            fp=io.BytesIO(b'{"error":"model not found"}'),
        )

    monkeypatch.setattr("promptkit.ollama.urlopen", failing_urlopen)
    with pytest.raises(OllamaError, match="model not found"):
        chat("http://localhost:11434", "missing", "system", "user")


def test_missing_catalog_is_reported_by_cli(tmp_path, capsys):
    assert main(["validate", "--prompts-dir", str(tmp_path)]) == 2
    assert "catalog not found" in capsys.readouterr().err
