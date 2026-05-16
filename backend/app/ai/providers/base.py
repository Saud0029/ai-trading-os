from __future__ import annotations

from abc import ABC, abstractmethod

from app.ai.schemas.analysis import AIAnalysis, AnalysisContext


class AIProvider(ABC):
    @abstractmethod
    async def analyze(self, context: AnalysisContext) -> AIAnalysis: ...

    @property
    @abstractmethod
    def provider_name(self) -> str: ...
