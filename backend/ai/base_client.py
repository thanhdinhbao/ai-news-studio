from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseAIClient(ABC):
    @abstractmethod
    def test_connection(self) -> Dict[str, Any]:
        """Verify API key or cookies and return status."""
        pass

    @abstractmethod
    def generate_text(self, prompt: str, temperature: float = 0.7, max_tokens: int = 2048) -> str:
        """Generate raw text response."""
        pass
