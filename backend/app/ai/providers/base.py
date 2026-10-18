"""Yapay zekâ sağlayıcı arayüzü. Uygulamanın geri kalanı yalnızca bunu bilir;
Gemini yerine başka bir sağlayıcıya geçmek için sadece yeni bir adaptör yazılır."""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Sequence

from pydantic import BaseModel


@dataclass(frozen=True)
class ImagePart:
    data: bytes
    mime_type: str = "image/jpeg"


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0

    def __add__(self, other: "Usage") -> "Usage":
        return Usage(
            self.input_tokens + other.input_tokens,
            self.output_tokens + other.output_tokens,
            self.thinking_tokens + other.thinking_tokens,
        )


@dataclass
class AIResult:
    text: str  # modelin ham JSON cevabı
    usage: Usage
    model: str
    latency_s: float


class AIError(Exception):
    """kind: rate_limit | daily_quota | server | auth | blocked | other"""

    def __init__(self, kind: str, message: str, retry_after: float | None = None):
        super().__init__(message)
        self.kind = kind
        self.retry_after = retry_after


class AIProvider(ABC):
    model: str

    @abstractmethod
    def generate_structured(
        self, *, system: str, prompt: str, images: Sequence[ImagePart], schema: type[BaseModel]
    ) -> AIResult:
        """Görseller + komutla çağırır, `schema`ya uygun JSON metnini döndürür."""
