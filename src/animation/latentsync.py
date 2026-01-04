import logging
import subprocess
import sys
from pathlib import Path
from typing import Optional, Union

import torch

from src.animation.base import BaseAnimator, AnimationType, AnimationResult
from src.config import LatentSyncConfig

logger = logging.getLogger(__name__)


class LatentSyncAnimator(BaseAnimator):

    def __init__(
        self,
        config: LatentSyncConfig,
        device: str = "cuda",
        dtype: str = "float16",
    ):
        super().__init__(device, dtype)
        self.config = config
        self._pipeline = None

    @property
    def name(self) -> str:
        return "latentsync"

    @property
    def supported_types(self) -> list[AnimationType]:
        return [AnimationType.LIP_SYNC, AnimationType.TALKING_AVATAR]

    @property
    def min_vram_gb(self) -> int:
        return 8 if self.config.version == "1.5" else 18

    def _check_installation(self) -> bool:
        repo_path = Path(self.config.model_path)
        if not repo_path.exists():
            return False
        checkpoint = repo_path / "checkpoints" / "latentsync_unet.pt"
        return checkpoint.exists()

    def load_model(self) -> None:
        if self._is_loaded:
            return

        if not self._check_installation():
            logger.warning("LatentSync models not found. Please run setup script.")
            raise RuntimeError("LatentSync not installed. Run: scripts/setup_latentsync.sh")

        try:
            repo_path = Path(self.config.model_path)
            sys.path.insert(0, str(repo_path))

            logger.info("Loading LatentSync pipeline...")

            from omegaconf import OmegaConf
            from diffusers import AutoencoderKL, DDIMScheduler

            config_path = repo_path / "configs" / "unet" / "stage2_512.yaml"
            if config_path.exists():
                self._model_config = OmegaConf.load(config_path)

            logger.info("LatentSync configuration loaded")
            self._is_loaded = True

        except ImportError as e:
            logger.error(f"Missing dependencies for LatentSync: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to load LatentSync: {e}")
            raise

    def generate(
        self,
        video_path: Union[str, Path],
        audio_path: Union[str, Path],
        output_path: Union[str, Path],
        inference_steps: Optional[int] = None,
        guidance_scale: Optional[float] = None,
        **kwargs
    ) -> AnimationResult:
        video_path = Path(video_path)
        audio_path = Path(audio_path)
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        steps = inference_steps or self.config.inference_steps
        guidance = guidance_scale or self.config.guidance_scale

        logger.info(f"Generating lip-sync with LatentSync...")
        logger.info(f"  Video: {video_path}")
        logger.info(f"  Audio: {audio_path}")
        logger.info(f"  Steps: {steps}, Guidance: {guidance}")

        repo_path = Path(self.config.model_path)
        infer_script = repo_path / "scripts" / "inference.py"

        if infer_script.exists():
            config_version = "stage2_512" if self.config.version == "1.6" else "stage2"
            config_path = repo_path / "configs" / "unet" / f"{config_version}.yaml"

            cmd = [
                sys.executable, "-m", "scripts.inference",
                "--unet_config_path", str(config_path),
                "--inference_ckpt_path", str(repo_path / "checkpoints" / "latentsync_unet.pt"),
                "--video_path", str(video_path),
                "--audio_path", str(audio_path),
                "--video_out_path", str(output_path),
                "--inference_steps", str(steps),
                "--guidance_scale", str(guidance),
            ]

            if self.config.enable_deepcache:
                cmd.append("--enable_deepcache")
                cmd.extend(["--cache_interval", str(self.config.cache_interval)])

            result = subprocess.run(cmd, capture_output=True, text=True, cwd=str(repo_path))
            if result.returncode != 0:
                logger.error(f"LatentSync failed: {result.stderr}")
                raise RuntimeError(f"LatentSync generation failed: {result.stderr}")

        return AnimationResult(
            video_path=output_path,
            audio_path=audio_path,
            fps=25,
            width=self.config.width,
            height=self.config.height,
            engine=self.name,
            metadata={
                "inference_steps": steps,
                "guidance_scale": guidance,
                "version": self.config.version,
            }
        )

    def sync_from_image(
        self,
        image_path: Union[str, Path],
        audio_path: Union[str, Path],
        output_path: Union[str, Path],
        **kwargs
    ) -> AnimationResult:
        from src.utils.video import create_static_video

        image_path = Path(image_path)
        audio_path = Path(audio_path)
        temp_video = output_path.parent / f"temp_{output_path.stem}.mp4"

        static_video = create_static_video(
            image_path,
            audio_path,
            temp_video,
            fps=25,
        )

        result = self.generate(static_video, audio_path, output_path, **kwargs)

        if temp_video.exists():
            temp_video.unlink()

        return result
