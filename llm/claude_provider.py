from typing import List

import anthropic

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
            return RecommendationsResponse(recommendations=[])

        user_content = build_user_content(candidates, budget)

        response = self.client.messages.parse(
            model=CLAUDE_MODEL,
            max_tokens=4000,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_content}],
            output_format=RecommendationsResponse,
        )

        return response.parsed_output
