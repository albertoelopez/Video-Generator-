import logging
import subprocess
import sys
from pathlib import Path
from typing import Optional, Union

import torch

from src.animation.base import BaseAnimator, AnimationType, AnimationResult
from src.config import EchoMimicV3Config

logger = logging.getLogger(__name__)


class EchoMimicV3Animator(BaseAnimator):

    def __init__(
        self,
        config: EchoMimicV3Config,
        device: str = "cuda",
        dtype: str = "float16",
    ):
        super().__init__(device, dtype)
        self.config = config
        self._pipeline = None
        self._audio_processor = None
        self._face_detector = None

    @property
    def name(self) -> str:
        return "echomimic_v3"

    @property
    def supported_types(self) -> list[AnimationType]:
        return [AnimationType.TALKING_AVATAR, AnimationType.FULL_BODY]

    @property
    def min_vram_gb(self) -> int:
        return 12

    def _check_installation(self) -> bool:
        repo_path = Path(self.config.model_path)
        if not repo_path.exists():
            return False
        required_files = [
            repo_path / "transformer" / "diffusion_pytorch_model.safetensors",
        ]
        return all(f.exists() for f in required_files)

    def load_model(self) -> None:
        if self._is_loaded:
            return

        if not self._check_installation():
            logger.warning("EchoMimic V3 models not found. Please run setup script.")
            raise RuntimeError("EchoMimic V3 not installed. Run: scripts/setup_echomimic.sh")

        try:
            repo_path = Path(self.config.model_path)
            sys.path.insert(0, str(repo_path))

            logger.info("Loading EchoMimic V3 pipeline...")

            from omegaconf import OmegaConf
            from transformers import Wav2Vec2Processor, Wav2Vec2Model
            from diffusers import FlowMatchEulerDiscreteScheduler, AutoencoderKLWan
            from transformers import CLIPVisionModel, AutoTokenizer, UMT5EncoderModel

            config_path = repo_path / "config" / "config.yaml"
            if config_path.exists():
                model_config = OmegaConf.load(config_path)
            else:
                model_config = None

            self._audio_processor = Wav2Vec2Processor.from_pretrained(
                str(repo_path / "wav2vec2-base-960h")
            )
            self._audio_model = Wav2Vec2Model.from_pretrained(
                str(repo_path / "wav2vec2-base-960h")
            ).to(self.device)

            logger.info("EchoMimic V3 audio processor loaded")
            self._is_loaded = True

        except ImportError as e:
            logger.error(f"Missing dependencies for EchoMimic V3: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load EchoMimic V3: {e}")
            raise

    def generate(
        self,
        image_path: Union[str, Path],
        audio_path: Union[str, Path],
        output_path: Union[str, Path],
        prompt: Optional[str] = None,
        guidance_scale: Optional[float] = None,
        audio_guidance_scale: Optional[float] = None,
        num_inference_steps: Optional[int] = None,
        **kwargs
    ) -> AnimationResult:
        image_path = Path(image_path)
        audio_path = Path(audio_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        guidance = guidance_scale or self.config.guidance_scale
        audio_guidance = audio_guidance_scale or self.config.audio_guidance_scale
        steps = num_inference_steps or self.config.num_inference_steps

        logger.info(f"Generating animation with EchoMimic V3...")
        logger.info(f"  Image: {image_path}")
        logger.info(f"  Audio: {audio_path}")
        logger.info(f"  Steps: {steps}, Guidance: {guidance}, Audio Guidance: {audio_guidance}")

        repo_path = Path(self.config.model_path)
        infer_script = repo_path / "infer.py"

        if infer_script.exists():
            cmd = [
                sys.executable, str(infer_script),
                "--image_path", str(image_path),
                "--audio_path", str(audio_path),
                "--output_path", str(output_path),
                "--guidance_scale", str(guidance),
                "--audio_guidance_scale", str(audio_guidance),
                "--num_inference_steps", str(steps),
            ]
            if prompt:
                cmd.extend(["--prompt", prompt])

            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo_path))
            if result.returncode != 0:
                logger.error(f"EchoMimic V3 failed: {result.stderr}")
                raise RuntimeError(f"EchoMimic V3 generation failed: {result.stderr}")

        return AnimationResult(
            video_path=output_path,
            audio_path=audio_path,
            fps=self.config.fps,
            width=self.config.width,
            height=self.config.height,
            engine=self.name,
            metadata={
                "guidance_scale": guidance,
                "audio_guidance_scale": audio_guidance,
                "num_inference_steps": steps,
                "prompt": prompt,
            }
        )

    def generate_direct(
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
