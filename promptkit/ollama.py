import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class OllamaError(Exception):
    """Raised when Ollama cannot return a usable chat response."""


def chat(
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    timeout: float = 120.0,
) -> str:
    endpoint = f"{base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "stream": False,
        "options": {"temperature": 0},
    }
    request = Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        try:
            error_body = json.loads(error.read().decode("utf-8"))
        except (UnicodeError, json.JSONDecodeError):
            error_body = {}
        detail = error_body.get("error") if isinstance(error_body, dict) else None
        suffix = f": {detail}" if isinstance(detail, str) else ""
        raise OllamaError(
            f"Ollama returned HTTP {error.code} at {endpoint}{suffix}"
        ) from error
    except (URLError, TimeoutError) as error:
        raise OllamaError(f"could not reach Ollama at {endpoint}: {error}") from error
    except (UnicodeError, json.JSONDecodeError) as error:
        raise OllamaError(f"Ollama returned invalid JSON at {endpoint}") from error

    message = result.get("message") if isinstance(result, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, str):
        raise OllamaError(f"Ollama response at {endpoint} has no message content")
    return content
