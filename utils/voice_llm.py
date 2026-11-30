"""LLM-based structured extraction for voice commands, with rule-based fallback.

The transcript and the current catalog go to an LLM (Claude or OpenAI, chosen
with VOICE_LLM_PROVIDER), which must answer with a `VoiceCommand` validated by
Pydantic through the provider's structured outputs. Any failure
(no API key, network error, refusal, invalid output) falls back to the
rule-based parser, so the voice flow never depends on the LLM being available.
"""

from __future__ import annotations

import logging
import os
from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, Field

from utils.voice_parser import match_catalog, parse_voice_command

logger = logging.getLogger(__name__)

DEFAULT_MODELS = {"anthropic": "claude-opus-5-5", "openai": "gpt-5-mini"}

Action = Literal["ingreso", "egreso", "produccion"]
Unit = Literal["kg", "g", "litro", "ml", "unidad", "docena", "paquete", "bolsa", "caja", "saco"]


class VoiceCommand(BaseModel):
    """Structured interpretation of one spoken inventory command."""

    accion: Action | None = Field(
        description="ingreso = stock comes in, egreso = stock goes out (use, waste, dispatch), "
        "produccion = a production run. null if the speaker did not say."
    )
    producto: str | None = Field(description="Exact name from the catalog, or null if none matches.")
    cantidad: float | None = Field(description="Numeric quantity as spoken (e.g. 'medio' = 0.5), or null.")
    unidad: Unit | None = Field(description="Unit as spoken, normalized to the allowed values, or null.")


SYSTEM_PROMPT = """\
You turn short Spanish (Argentina) voice transcripts from a small food factory into a structured
inventory command. Transcripts come from speech recognition, so expect missing punctuation,
voseo ("agregá"), numbers written as words and minor recognition errors.

Rules:
- Only fill a field when the transcript supports it. Use null instead of guessing.
- producto must be copied exactly from the catalog below; pick the closest entry when the
  speaker uses a short or misrecognized form ("queso" -> "Queso Paraguay"). If nothing in the
  catalog plausibly matches, return null.
- Keep the quantity in the unit that was spoken; do not convert units.
"""


def llm_enabled() -> bool:
    return os.environ.get("VOICE_LLM_ENABLED", "false").lower() in ("1", "true", "yes")


def llm_provider() -> str:
    provider = os.environ.get("VOICE_LLM_PROVIDER", "openai").lower()
    if provider not in DEFAULT_MODELS:
        raise ValueError(f"Unknown VOICE_LLM_PROVIDER: {provider}")
    return provider


def llm_model(provider: str) -> str:
    return os.environ.get("VOICE_LLM_MODEL") or DEFAULT_MODELS[provider]


def _catalog_block(catalog: Sequence[str]) -> str:
    return "Catalog:\n" + "\n".join(f"- {name}" for name in sorted(catalog))


def _extract_anthropic(text: str, catalog: Sequence[str], client, model: str) -> VoiceCommand:
    import anthropic

    client = client or anthropic.Anthropic(timeout=20.0, max_retries=1)
    response = client.beta.messages.parse(
        model=model,
        max_tokens=2048,
        # Short extraction task: low effort keeps latency and cost down.
        output_config={"effort": "low"},
        # On a policy refusal, let the API retry on a fallback model in the same call.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=[
            {"type": "text", "text": SYSTEM_PROMPT},
            {"type": "text", "text": _catalog_block(catalog)},
        ],
        messages=[{"role": "user", "content": f"Transcript: {text}"}],
        output_format=VoiceCommand,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("LLM declined the request")
    if response.parsed_output is None:
        raise ValueError(f"No structured output (stop_reason={response.stop_reason})")
    return response.parsed_output


def _extract_openai(text: str, catalog: Sequence[str], client, model: str) -> VoiceCommand:
    import openai

    client = client or openai.OpenAI(timeout=20.0, max_retries=1)
    response = client.responses.parse(
        model=model,
        instructions=f"{SYSTEM_PROMPT}\n{_catalog_block(catalog)}",
        input=f"Transcript: {text}",
        text_format=VoiceCommand,
        max_output_tokens=2048,
    )
    if response.output_parsed is None:
        raise ValueError("No structured output (refusal or incomplete response)")
    return response.output_parsed


def extract_with_llm(
    text: str,
    catalog: Sequence[str],
    client=None,
    model: str | None = None,
    provider: str | None = None,
) -> VoiceCommand:
    """Call the configured provider with structured outputs. Raises on any API or validation problem."""
    provider = provider or llm_provider()
    model = model or llm_model(provider)
    extract = _extract_anthropic if provider == "anthropic" else _extract_openai
    command = extract(text, catalog, client, model)
    # Guard against a product name outside the catalog.
    if command.producto is not None and command.producto not in catalog:
        command.producto = match_catalog(command.producto, catalog)
    return command


def interpret_voice_command(text: str, catalog: Sequence[str], use_llm: bool | None = None) -> dict:
    """Return the parsed command plus `fuente` ("llm" or "reglas")."""
    use_llm = llm_enabled() if use_llm is None else use_llm
    if use_llm:
        try:
            command = extract_with_llm(text, catalog)
            return {"texto_original": text, **command.model_dump(), "fuente": "llm"}
        except Exception:  # noqa: BLE001 - any failure falls back to the rules
            logger.warning("LLM extraction failed; using rule-based parser", exc_info=True)
    return {**parse_voice_command(text, catalog), "fuente": "reglas"}
