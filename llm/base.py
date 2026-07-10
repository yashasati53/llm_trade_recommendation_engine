from abc import ABC, abstractmethod
from typing import List

from models import Candidate, RecommendationsResponse


class LLMProvider(ABC):
    @abstractmethod
    def analyze(self, candidates: List[Candidate], budget: float) -> RecommendationsResponse:
        ...
