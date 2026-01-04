from abc import ABC, abstractmethod
from pathlib import Path
from typing import Optional, Union
import torch


class BaseTTS(ABC):

    def __init__(self, device: str = "cuda"):
        self.device = device
        self._model = None

    @abstractmethod
    def load_model(self) -> None:
        pass

    @abstractmethod
    def generate(
        self,
        text: str,
        output_path: Optional[Union[str, Path]] = None,
        **kwargs
    ) -> tuple[torch.Tensor, int]:
        pass

    @abstractmethod
    def get_sample_rate(self) -> int:
        pass

    def is_loaded(self) -> bool:
        return self._model is not None

    def unload_model(self) -> None:
        if self._model is not None:
            del self._model
            self._model = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
