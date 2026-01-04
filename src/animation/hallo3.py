import logging
import subprocess
import sys
from pathlib import Path
from typing import Optional, Union

import torch

from src.animation.base import BaseAnimator, AnimationType, AnimationResult
from src.config import Hallo3Config

logger = logging.getLogger(__name__)


class Hallo3Animator(BaseAnimator):

    def __init__(
        self,
        config: Hallo3Config,
        device: str = "cuda",
        dtype: str = "bfloat16",
    ):
        super().__init__(device, dtype)
        self.config = config
        self._generator = None

    @property
    def name(self) -> str:
        return "hallo3"

    @property
    def supported_types(self) -> list[AnimationType]:
        return [AnimationType.TALKING_AVATAR]

    @property
    def min_vram_gb(self) -> int:
        return 24

    def _check_installation(self) -> bool:
        repo_path = Path(self.config.model_path)
        if not repo_path.exists():
            return False
        pretrained = repo_path / "pretrained_models"
        return pretrained.exists()

    def load_model(self) -> None:
        if self._is_loaded:
            return

        if not self._check_installation():
            logger.warning("Hallo3 models not found. Please run setup script.")
            raise RuntimeError("Hallo3 not installed. Run: scripts/setup_hallo3.sh")

        try:
            repo_path = Path(self.config.model_path)
            sys.path.insert(0, str(repo_path))

            logger.info("Loading Hallo3 generator...")

            from omegaconf import OmegaConf

            config_path = repo_path / "configs" / "inference.yaml"
            if config_path.exists():
                self._model_config = OmegaConf.load(config_path)

            logger.info("Hallo3 configuration loaded")
            self._is_loaded = True

        except ImportError as e:
            logger.error(f"Missing dependencies for Hallo3: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load Hallo3: {e}")
            raise

    def generate(
        self,
        image_path: Union[str, Path],
        audio_path: Union[str, Path],
        output_path: Union[str, Path],
        prompt: Optional[str] = None,
        **kwargs
    ) -> AnimationResult:
        image_path = Path(image_path)
        audio_path = Path(audio_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        logger.info(f"Generating animation with Hallo3...")
        logger.info(f"  Image: {image_path}")
        logger.info(f"  Audio: {audio_path}")
        logger.info(f"  Prompt: {prompt}")

        repo_path = Path(self.config.model_path)

        input_file = output_path.parent / "hallo3_input.txt"
        prompt_text = prompt or "A person speaking naturally"
        with open(input_file, "w") as f:
            f.write(f"{prompt_text}@@{image_path}@@{audio_path}\n")

        script_path = repo_path / "scripts" / "inference_long_batch.sh"
        if script_path.exists():
            cmd = [
                "bash", str(script_path),
                str(input_file),
                str(output_path.parent),
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo_path))
            if result.returncode != 0:
                logger.error(f"Hallo3 failed: {result.stderr}")
                raise RuntimeError(f"Hallo3 generation failed: {result.stderr}")

        if input_file.exists():
            input_file.unlink()

        return AnimationResult(
            video_path=output_path,
            audio_path=audio_path,
            fps=self.config.sampling_fps,
            width=self.config.width,
            height=self.config.height,
            engine=self.name,
            metadata={
                "prompt": prompt,
                "sampling_num_frames": self.config.sampling_num_frames,
            }
        )

    def generate_with_gradio(
        self,
        image_path: Union[str, Path],
        audio_path: Union[str, Path],
        output_path: Union[str, Path],
        prompt: Optional[str] = None,
        **kwargs
    ) -> AnimationResult:
        if not self._is_loaded:
            self.load_model()

        return self.generate(image_path, audio_path, output_path, prompt, **kwargs)
