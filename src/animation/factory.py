import logging
from typing import Optional, Literal

from src.animation.base import BaseAnimator, AnimationType
from src.animation.echomimic_v3 import EchoMimicV3Animator
from src.animation.latentsync import LatentSyncAnimator
from src.animation.hallo3 import Hallo3Animator
from src.config import AnimationConfig

logger = logging.getLogger(__name__)

AnimatorType = Literal["echomimic_v3", "latentsync", "hallo3", "auto"]


class AnimatorFactory:

    def __init__(self, config: AnimationConfig, device: str = "cuda"):
        self.config = config
        self.device = device
        self._animators: dict[str, BaseAnimator] = {}

    def get_animator(self, name: Optional[AnimatorType] = None) -> BaseAnimator:
        name = name or self.config.default_engine

        if name == "auto":
            name = self._select_best_animator()

        if name in self._animators:
            return self._animators[name]

        animator = self._create_animator(name)
        self._animators[name] = animator
        return animator

    def _create_animator(self, name: str) -> BaseAnimator:
        if name == "echomimic_v3":
            return EchoMimicV3Animator(
                config=self.config.echomimic_v3,
                device=self.device,
            )
        elif name == "latentsync":
            return LatentSyncAnimator(
                config=self.config.latentsync,
                device=self.device,
            )
        elif name == "hallo3":
            return Hallo3Animator(
                config=self.config.hallo3,
                device=self.device,
            )
        else:
            raise ValueError(f"Unknown animator: {name}")

    def _select_best_animator(self) -> str:
        vram = BaseAnimator.get_available_vram()
        logger.info(f"Available VRAM: {vram:.1f} GB")

        if vram >= 24:
            return "hallo3"
        elif vram >= 12:
            return "echomimic_v3"
        else:
            return "latentsync"

    def get_animator_for_type(self, animation_type: AnimationType) -> BaseAnimator:
        priority_order = {
            AnimationType.TALKING_AVATAR: ["hallo3", "echomimic_v3", "latentsync"],
            AnimationType.FULL_BODY: ["echomimic_v3"],
            AnimationType.LIP_SYNC: ["latentsync", "echomimic_v3"],
        }

        for name in priority_order.get(animation_type, []):
            try:
                animator = self.get_animator(name)
                if animator.supports_type(animation_type) and animator.can_run():
                    return animator
            except Exception as e:
                logger.warning(f"Animator {name} not available: {e}")
                continue

        raise RuntimeError(f"No animator available for {animation_type}")

    def list_available(self) -> list[str]:
        available = []
        for name in ["echomimic_v3", "latentsync", "hallo3"]:
            try:
                animator = self._create_animator(name)
                if animator.can_run():
                    available.append(name)
            except Exception:
                continue
        return available

    def unload_all(self) -> None:
        for animator in self._animators.values():
            animator.unload_model()
        self._animators.clear()
