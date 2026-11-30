from types import SimpleNamespace

from utils import voice_llm
from utils.voice_llm import VoiceCommand, extract_with_llm, interpret_voice_command

CATALOG = ["Leche", "Queso Paraguay"]


class FakeMessages:
    def __init__(self, response):
        self.response = response
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return self.response


def fake_client(parsed, stop_reason="end_turn"):
    messages = FakeMessages(SimpleNamespace(parsed_output=parsed, stop_reason=stop_reason))
    return SimpleNamespace(beta=SimpleNamespace(messages=messages)), messages


def test_extract_with_llm_returns_structured_command_and_sends_catalog():
    command = VoiceCommand(accion="egreso", producto="Leche", cantidad=3, unidad="litro")
    client, messages = fake_client(command)

    result = extract_with_llm("descontar 3 litros de leche", CATALOG, client=client, provider="anthropic")

    assert result == command
    request = messages.calls[0]
    assert request["output_format"] is VoiceCommand
    assert "- Leche" in request["system"][1]["text"]


def test_product_outside_catalog_is_mapped_to_closest_entry():
    client, _ = fake_client(VoiceCommand(accion="ingreso", producto="queso paraguayo", cantidad=1, unidad="kg"))
    assert extract_with_llm("...", CATALOG, client=client, provider="anthropic").producto == "Queso Paraguay"


def test_refusal_raises():
    client, _ = fake_client(None, stop_reason="refusal")
    try:
        extract_with_llm("...", CATALOG, client=client, provider="anthropic")
    except RuntimeError:
        return
    raise AssertionError("expected RuntimeError")


class FakeResponses:
    def __init__(self, parsed):
        self.parsed = parsed
        self.calls = []

    def parse(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(output_parsed=self.parsed)


def test_openai_provider_uses_responses_parse_with_schema():
    command = VoiceCommand(accion="ingreso", producto="Leche", cantidad=5, unidad="litro")
    responses = FakeResponses(command)
    client = SimpleNamespace(responses=responses)

    result = extract_with_llm("entraron 5 litros de leche", CATALOG, client=client, provider="openai")

    assert result == command
    request = responses.calls[0]
    assert request["text_format"] is VoiceCommand
    assert request["model"] == "gpt-5-mini"
    assert "- Queso Paraguay" in request["instructions"]


def test_openai_without_parsed_output_raises():
    client = SimpleNamespace(responses=FakeResponses(None))
    try:
        extract_with_llm("...", CATALOG, client=client, provider="openai")
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_unknown_provider_is_rejected(monkeypatch):
    monkeypatch.setenv("VOICE_LLM_PROVIDER", "nope")
    try:
        voice_llm.llm_provider()
    except ValueError:
        return
    raise AssertionError("expected ValueError")


def test_interpret_uses_llm_when_enabled(monkeypatch):
    monkeypatch.setattr(
        voice_llm,
        "extract_with_llm",
        lambda text, catalog: VoiceCommand(accion="ingreso", producto="Leche", cantidad=2, unidad="litro"),
    )
    result = interpret_voice_command("entraron dos litros de leche", CATALOG, use_llm=True)
    assert result["fuente"] == "llm"
    assert result["cantidad"] == 2


def test_interpret_falls_back_to_rules_when_llm_fails(monkeypatch):
    def boom(text, catalog):
        raise ConnectionError("no network")

    monkeypatch.setattr(voice_llm, "extract_with_llm", boom)
    result = interpret_voice_command("descontar 3 litros de leche", CATALOG, use_llm=True)
    assert result["fuente"] == "reglas"
    assert (result["accion"], result["producto"], result["cantidad"]) == ("egreso", "Leche", 3.0)


def test_interpret_uses_rules_when_disabled(monkeypatch):
    monkeypatch.setenv("VOICE_LLM_ENABLED", "false")
    assert interpret_voice_command("sumar 1 kilo de leche", CATALOG)["fuente"] == "reglas"
