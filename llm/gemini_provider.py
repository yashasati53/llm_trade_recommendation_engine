import json
import re
import time
from typing import List

from google import genai
from pydantic import ValidationError

from api_logger import record_api_call
from config import GEMINI_API_KEY, GEMINI_MODEL, MAX_RECOMMENDATIONS
from llm.base import LLMProvider
from llm.prompts import SYSTEM_PROMPT, build_user_content
from models import Candidate, Recommendation, RecommendationsResponse

# Gemini's schema support doesn't handle $ref/$defs (what
# RecommendationsResponse.model_json_schema() produces for the nested
# Recommendation model) -- it's silently ignored rather than erroring, so the
# schema is hand-flattened here instead.
_RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "recommendations": {
            "type": "array",
            "maxItems": 5,
            "items": {
                "type": "object",
                "properties": {
                    "ticker": {"type": "string"},
                    "action": {"type": "string", "enum": ["BUY", "SELL"]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "target_pct": {"type": "number"},
                    "stoploss_pct": {"type": "number"},
                    "budget_allocation_pct": {"type": "number", "minimum": 0, "maximum": 100},
                    "rationale": {"type": "string"},
                },
                "required": [
                    "ticker",
                    "action",
                    "confidence",
                    "target_pct",
                    "stoploss_pct",
                    "budget_allocation_pct",
                    "rationale",
                ],
            },
        },
    },
    "required": ["recommendations"],
}

_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL)
_JSON_DECODER = json.JSONDecoder()


def _parse_json_response(text: str):
    """Gemini's mime_type=application/json is a soft hint, not a hard
    constraint -- in testing it sometimes wrapped output in markdown fences,
    added trailing prose after the JSON, or returned a bare array instead of
    the requested {"recommendations": [...]} object. This parses the JSON
    payload out regardless of which variant came back.

    Uses JSONDecoder.raw_decode rather than slicing to the last '}'/']' --
    trailing content after a complete JSON value (e.g. a stray closing brace
    mentioned in trailing prose) can make a naive rfind-based slice overshoot
    and pull in extra, invalid data. raw_decode parses exactly one JSON value
    from a starting index and simply ignores whatever follows it.
    """
    text = text.strip()
    fence_match = _FENCE_RE.search(text)
    candidate_texts = [fence_match.group(1).strip()] if fence_match else []
    candidate_texts.append(text)

    for candidate in candidate_texts:
        # Start from whichever bracket appears first -- trying "{" and "["
        # independently would let an array-first string succeed on "{" by
        # matching a nested object partway through, silently truncating the
        # result to that inner object instead of the full array.
        positions = [p for p in (candidate.find("{"), candidate.find("[")) if p != -1]
        if not positions:
            continue
        start = min(positions)
        try:
            obj, _ = _JSON_DECODER.raw_decode(candidate, start)
            return obj
        except json.JSONDecodeError:
            continue

    raise ValueError(f"Could not parse JSON from Gemini response: {text[:500]!r}")


class GeminiProvider(LLMProvider):
    def __init__(self):
        self._client = None

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            self._client = genai.Client(api_key=GEMINI_API_KEY or None)
        return self._client

    def analyze(self, candidates: List[Candidate], budget: float) -> RecommendationsResponse:
        if not candidates:
            record_api_call(
                service="llm.gemini",
                endpoint=f"model:{GEMINI_MODEL}",
                status="SKIPPED",
                details="No candidates provided for analysis",
            )
            return RecommendationsResponse(recommendations=[])

        user_content = build_user_content(candidates, budget)
        system_instruction = (
            SYSTEM_PROMPT
            + '\n\nRespond with ONLY a single raw JSON object of the form '
            '{"recommendations": [...]}. No markdown code fences, no prose '
            "before or after the JSON."
        )

        start_time = time.time()
        try:
            interaction = self.client.interactions.create(
                model=GEMINI_MODEL,
                system_instruction=system_instruction,
                input=user_content,
                response_format={
                    "type": "text",
                    "mime_type": "application/json",
                    "schema": _RESPONSE_SCHEMA,
                },
            )
            latency = (time.time() - start_time) * 1000

            parsed = _parse_json_response(interaction.output_text)
            if isinstance(parsed, list):
                parsed = {"recommendations": parsed}

            raw_items = parsed.get("recommendations", []) if isinstance(parsed, dict) else []
            valid_recommendations = []
            for item in raw_items:
                try:
                    valid_recommendations.append(Recommendation.model_validate(item))
                except ValidationError as e:
                    print(f"[gemini] dropping malformed recommendation: {item} ({e})")

            final_recs = valid_recommendations[:MAX_RECOMMENDATIONS]
            record_api_call(
                service="llm.gemini",
                endpoint=f"model:{GEMINI_MODEL}",
                status="SUCCESS",
                status_code=200,
                latency_ms=latency,
                details=f"Analyzed {len(candidates)} candidates, generated {len(final_recs)} recommendations",
            )
            return RecommendationsResponse(recommendations=final_recs)
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            record_api_call(
                service="llm.gemini",
                endpoint=f"model:{GEMINI_MODEL}",
                status="FAILED",
                status_code=500,
                latency_ms=latency,
                details=f"Gemini API analysis failed: {e}",
            )
            raise

