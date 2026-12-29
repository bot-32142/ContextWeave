from __future__ import annotations

import base64
from types import SimpleNamespace
from unittest.mock import patch

from context_aware_translation.config import ImageReembeddingConfig
from context_aware_translation.llm.image_backends.openai_backend import OpenAIImageGenerator


async def test_image_edit_uses_default_model_and_omits_unset_parameters() -> None:
    with patch("context_aware_translation.llm.image_backends.openai_backend.OpenAI") as client:
        generator = OpenAIImageGenerator(ImageReembeddingConfig(api_key="test-key", backend="openai"))
    edit = client.return_value.images.edit
    edit.return_value = SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(b"edited"))])

    result = await generator.edit_image(b"source", "image/png", [("Hello", "你好")])

    assert result == b"edited"
    request = edit.call_args.kwargs
    assert set(request) == {"model", "image", "prompt"}
    assert request["model"] == "gpt-image-2.6-sunburst"
    assert request["image"].getvalue() == b"source"
    assert "你好" in request["prompt"]


async def test_image_edit_respects_custom_model_and_explicit_parameters() -> None:
    config = ImageReembeddingConfig(
        api_key="test-key",
        backend="openai",
        model="custom-image-editor",
        kwargs={"response_format": "b64_json", "quality": "high", "size": None},
    )
    with patch("context_aware_translation.llm.image_backends.openai_backend.OpenAI") as client:
        generator = OpenAIImageGenerator(config)
    edit = client.return_value.images.edit
    edit.return_value = SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(b"edited"))])

    await generator.edit_image(b"source", "image/png", [("Hello", "你好")])

    request = edit.call_args.kwargs
    assert request["model"] == "custom-image-editor"
    assert request["response_format"] == "b64_json"
    assert request["quality"] == "high"
    assert "size" not in request
