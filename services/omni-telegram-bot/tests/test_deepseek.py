import asyncio
import os

import pytest

from bot import deepseek
from bot.config import settings


def test_build_system_prompt():
    p = deepseek.build_system_prompt("developpeur", "court", "fr")
    assert "developpeur" in p
    assert "francais" in p.lower()
    assert "concise" in p.lower()


def test_ask_without_key_raises():
    old = settings.deepseek_api_key
    settings.deepseek_api_key = ""
    try:
        with pytest.raises(deepseek.DeepSeekError):
            asyncio.run(deepseek.ask([{"role": "user", "content": "hi"}]))
    finally:
        settings.deepseek_api_key = old


@pytest.mark.skipif(not os.getenv("DEEPSEEK_API_KEY"), reason="integration: nécessite une vraie clé DeepSeek")
def test_integration_healthcheck():
    ok, msg = asyncio.run(deepseek.healthcheck())
    assert ok, msg
