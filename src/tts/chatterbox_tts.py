import logging
from pathlib import Path
from typing import Optional, Union

import torch
import torchaudio

from src.tts.base import BaseTTS

logger = logging.getLogger(__name__)


class ChatterboxTTS(BaseTTS):

    def __init__(
        self,
        device: str = "cuda",
        model_path: Optional[str] = None,
        emotion_exaggeration: float = 1.0,
    ):
        super().__init__(device)
        self.model_path = model_path
        self.emotion_exaggeration = emotion_exaggeration
        self._sample_rate = 24000

    def load_model(self) -> None:
        if self._model is not None:
            return

        try:
            from chatterbox.tts import ChatterboxTTS as ChatterboxModel

            logger.info("Loading Chatterbox TTS model...")
            self._model = ChatterboxModel.from_pretrained(device=self.device)
            self._sample_rate = self._model.sr
            logger.info(f"Chatterbox TTS loaded successfully (sample rate: {self._sample_rate})")

        except ImportError:
            logger.error("Chatterbox TTS not installed. Run: pip install chatterbox-tts")
            raise
        except Exception as e:
            logger.error(f"Failed to load Chatterbox TTS: {e}")
            raise

    def generate(
        self,
        text: str,
        output_path: Optional[Union[str, Path]] = None,
        emotion_exaggeration: Optional[float] = None,
        audio_prompt_path: Optional[Union[str, Path]] = None,
        **kwargs
    ) -> tuple[torch.Tensor, int]:
        if self._model is None:
            self.load_model()

        exaggeration = emotion_exaggeration or self.emotion_exaggeration

        logger.info(f"Generating speech for text: '{text[:50]}...' (emotion: {exaggeration})")

        generate_kwargs = {
            "exaggeration": exaggeration,
        }

        if audio_prompt_path:
            generate_kwargs["audio_prompt_path"] = str(audio_prompt_path)

        wav = self._model.generate(text, **generate_kwargs)

        if wav.dim() == 1:
            wav = wav.unsqueeze(0)

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            torchaudio.save(str(output_path), wav.cpu(), self._sample_rate)
            logger.info(f"Audio saved to: {output_path}")

        return wav, self._sample_rate

    def get_sample_rate(self) -> int:
        return self._sample_rate

    def generate_with_style(
        self,
        text: str,
        style_prompt: str,
        output_path: Optional[Union[str, Path]] = None,
        **kwargs
    ) -> tuple[torch.Tensor, int]:
        return self.generate(text, output_path, **kwargs)
