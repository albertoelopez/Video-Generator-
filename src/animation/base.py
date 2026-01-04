from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union, Literal
from enum import Enum

import torch


class AnimationType(str, Enum):
    TALKING_AVATAR = "talking_avatar"
    FULL_BODY = "full_body"
    LIP_SYNC = "lip_sync"


@dataclass
class AnimationResult:
    video_path: Path
    audio_path: Optional[Path] = None
    duration: float = 0.0
    fps: int = 25
    width: int = 512
    height: int = 512
    engine: str = ""
    metadata: dict = field(default_factory=dict)


class BaseAnimator(ABC):

    def __init__(
        self,
        device: str = "cuda",
        dtype: str = "float16",
    ):
        self.device = device
        self.dtype = getattr(torch, dtype) if isinstance(dtype, str) else dtype
        self._model = None
        self._is_loaded = False

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @property
    @abstractmethod
    def supported_types(self) -> list[AnimationType]:
        pass

    @property
    @abstractmethod
    def min_vram_gb(self) -> int:
        pass

    @abstractmethod
    def load_model(self) -> None:
        pass

    @abstractmethod
    def generate(
        self,
        image_path: Union[str, Path],
        audio_path: Union[str, Path],
        output_path: Union[str, Path],
        prompt: Optional[str] = None,
        **kwargs
    ) -> AnimationResult:
        pass

    def is_loaded(self) -> bool:
        return self._is_loaded

    def unload_model(self) -> None:
        if self._model is not None:
            del self._model
            self._model = None
            self._is_loaded = False
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    def supports_type(self, animation_type: AnimationType) -> bool:
        return animation_type in self.supported_types

    @staticmethod
    def get_available_vram() -> float:
        if not torch.cuda.is_available():
            return 0.0
        props = torch.cuda.get_device_properties(0)
        return props.total_memory / (1024**3)

    def can_run(self) -> bool:
        return self.get_available_vram() >= self.min_vram_gb
