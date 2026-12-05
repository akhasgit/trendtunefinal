import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

# The backend modules import each other by bare name, as uvicorn and Modal run them.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Dummy keys so modules that read them can be imported. No test makes a real API call.
os.environ.setdefault("OPENAI_API_KEY", "test-key")
os.environ.setdefault("XAI_API_KEY", "test-key")


def chat_reply(content: str):
    """Build an object shaped like an OpenAI chat completion with one choice."""
    message = SimpleNamespace(content=content)
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class FakeOpenAI:
    """Stands in for openai.OpenAI. Returns queued replies in order and records each request."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        return chat_reply(self.replies.pop(0))


@pytest.fixture
def fake_openai(monkeypatch):
    """Patch main.OpenAI with a FakeOpenAI. Call the fixture with the replies to queue."""
    import main

    def install(*replies):
        fake = FakeOpenAI(replies)
        monkeypatch.setattr(main, "OpenAI", lambda **_: fake)
        return fake

    return install
