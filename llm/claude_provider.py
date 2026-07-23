import time
from typing import List

import anthropic

from api_logger import record_api_call
from config import ANTHROPIC_API_KEY, CLAUDE_MODEL
from llm.base import LLMProvider
from llm.prompts import SYSTEM_PROMPT, build_user_content
from models import Candidate, RecommendationsResponse


class ClaudeProvider(LLMProvider):
    def __init__(self):
        self._client = None

    @property
    def client(self) -> anthropic.Anthropic:
        if self._client is None:
            self._client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY or None)
        return self._client

    def analyze(self, candidates: List[Candidate], budget: float) -> RecommendationsResponse:
        if not candidates:
            record_api_call(
                service="llm.claude",
                endpoint=f"model:{CLAUDE_MODEL}",
                status="SKIPPED",
                details="No candidates provided for analysis",
            )
            return RecommendationsResponse(recommendations=[])

        user_content = build_user_content(candidates, budget)

        start_time = time.time()
        try:
            response = self.client.messages.parse(
                model=CLAUDE_MODEL,
                max_tokens=4000,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_content}],
                output_format=RecommendationsResponse,
            )
            latency = (time.time() - start_time) * 1000
            recs = response.parsed_output.recommendations if response.parsed_output else []
            record_api_call(
                service="llm.claude",
                endpoint=f"model:{CLAUDE_MODEL}",
                status="SUCCESS",
                status_code=200,
                latency_ms=latency,
                details=f"Analyzed {len(candidates)} candidates, generated {len(recs)} recommendations",
            )
            return response.parsed_output
        except Exception as e:
            latency = (time.time() - start_time) * 1000
            record_api_call(
                service="llm.claude",
                endpoint=f"model:{CLAUDE_MODEL}",
                status="FAILED",
                status_code=500,
                latency_ms=latency,
                details=f"Claude API analysis failed: {e}",
            )
            raise

