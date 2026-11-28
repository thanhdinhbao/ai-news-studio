from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any

class BaseTTSEngine(ABC):
    @abstractmethod
    def get_available_voices(self) -> List[Dict[str, str]]:
        """Return list of voice options {id, name, gender, lang}."""
        pass

    @abstractmethod
    def synthesize(self, text: str, output_path: Path, voice: str, rate: str = "+0%", pitch: str = "+0Hz", volume: str = "+0%") -> Path:
        """Synthesize text to audio file."""
        pass
