import asyncio
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Union, Literal, Callable
from enum import Enum

from src.config import Config, get_config
from src.tts import ChatterboxTTS
from src.llm import LLMManager
from src.animation import AnimatorFactory, AnimationType
from src.utils.audio import convert_to_wav, get_audio_duration
from src.utils.video import merge_audio_video

logger = logging.getLogger(__name__)


class GenerationMode(str, Enum):
    TEXT_TO_VIDEO = "text_to_video"
    AUDIO_TO_VIDEO = "audio_to_video"
    LIP_SYNC = "lip_sync"


class GenerationStatus(str, Enum):
    PENDING = "pending"
    GENERATING_AUDIO = "generating_audio"
    ENHANCING_PROMPT = "enhancing_prompt"
    GENERATING_VIDEO = "generating_video"
    POST_PROCESSING = "post_processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class GenerationRequest:
    image_path: Optional[Union[str, Path]] = None
    video_path: Optional[Union[str, Path]] = None
    audio_path: Optional[Union[str, Path]] = None
    text: Optional[str] = None
    prompt: Optional[str] = None

    mode: GenerationMode = GenerationMode.TEXT_TO_VIDEO
    animator: Literal["echomimic_v3", "latentsync", "hallo3", "auto"] = "auto"

    enhance_prompt: bool = True
    emotion_exaggeration: float = 1.0

    output_dir: Optional[Union[str, Path]] = None
    output_name: Optional[str] = None


@dataclass
class GenerationResult:
    request_id: str
    status: GenerationStatus
    video_path: Optional[Path] = None
    audio_path: Optional[Path] = None
    error: Optional[str] = None
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    metadata: dict = field(default_factory=dict)

    @property
    def duration(self) -> float:
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return 0.0


class VideoGeneratorPipeline:

    def __init__(
        self,
        config: Optional[Config] = None,
        progress_callback: Optional[Callable[[str, float], None]] = None,
    ):
        self.config = config or get_config()
        self.progress_callback = progress_callback

        self._tts: Optional[ChatterboxTTS] = None
        self._llm: Optional[LLMManager] = None
        self._animator_factory: Optional[AnimatorFactory] = None
        self._initialized = False

    def _report_progress(self, status: str, progress: float) -> None:
        if self.progress_callback:
            self.progress_callback(status, progress)
        logger.info(f"Progress: {status} ({progress:.1%})")

    async def initialize(self) -> None:
        if self._initialized:
            return

        logger.info("Initializing Video Generator Pipeline...")

        self._tts = ChatterboxTTS(
            device=self.config.app.device,
            emotion_exaggeration=self.config.tts.chatterbox.emotion_exaggeration,
        )

        self._llm = LLMManager(self.config.llm)
        await self._llm.initialize()

        self._animator_factory = AnimatorFactory(
            self.config.animation,
            device=self.config.app.device,
        )

        self._initialized = True
        logger.info("Pipeline initialized successfully")

    def _ensure_output_dir(self, request: GenerationRequest) -> Path:
        if request.output_dir:
            output_dir = Path(request.output_dir)
        else:
            output_dir = Path(self.config.app.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        return output_dir

    def _generate_output_name(self, request: GenerationRequest) -> str:
        if request.output_name:
            return request.output_name
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"video_{timestamp}_{uuid.uuid4().hex[:8]}"

    async def generate(self, request: GenerationRequest) -> GenerationResult:
        await self.initialize()

        request_id = str(uuid.uuid4())
        result = GenerationResult(
            request_id=request_id,
            status=GenerationStatus.PENDING,
        )

        try:
            output_dir = self._ensure_output_dir(request)
            output_name = self._generate_output_name(request)

            if request.mode == GenerationMode.TEXT_TO_VIDEO:
                result = await self._text_to_video(request, result, output_dir, output_name)
            elif request.mode == GenerationMode.AUDIO_TO_VIDEO:
                result = await self._audio_to_video(request, result, output_dir, output_name)
            elif request.mode == GenerationMode.LIP_SYNC:
                result = await self._lip_sync(request, result, output_dir, output_name)
            else:
                raise ValueError(f"Unknown generation mode: {request.mode}")

            result.status = GenerationStatus.COMPLETED
            result.completed_at = datetime.now()

        except Exception as e:
            logger.exception(f"Generation failed: {e}")
            result.status = GenerationStatus.FAILED
            result.error = str(e)
            result.completed_at = datetime.now()

        return result

    async def _text_to_video(
        self,
        request: GenerationRequest,
        result: GenerationResult,
        output_dir: Path,
        output_name: str,
    ) -> GenerationResult:
        if not request.text:
            raise ValueError("Text is required for text_to_video mode")
        if not request.image_path:
            raise ValueError("Image is required for text_to_video mode")

        text = request.text
        if request.enhance_prompt and self._llm.is_available():
            self._report_progress("Enhancing prompt...", 0.1)
            result.status = GenerationStatus.ENHANCING_PROMPT
            text = await self._llm.enhance_prompt(text)
            result.metadata["enhanced_text"] = text
            logger.info(f"Enhanced text: {text}")

        self._report_progress("Generating speech...", 0.2)
        result.status = GenerationStatus.GENERATING_AUDIO

        audio_path = output_dir / f"{output_name}_audio.wav"
        wav, sr = self._tts.generate(
            text,
            output_path=audio_path,
            emotion_exaggeration=request.emotion_exaggeration,
        )
        result.audio_path = audio_path

        scene_prompt = request.prompt
        if not scene_prompt and self._llm.is_available():
            self._report_progress("Generating scene description...", 0.35)
            scene_prompt = await self._llm.generate_scene_description(text[:100])

        self._report_progress("Generating video animation...", 0.4)
        result.status = GenerationStatus.GENERATING_VIDEO

        animator = self._animator_factory.get_animator(request.animator)
        video_path = output_dir / f"{output_name}.mp4"

        animation_result = animator.generate(
            image_path=request.image_path,
            audio_path=audio_path,
            output_path=video_path,
            prompt=scene_prompt,
        )

        result.video_path = animation_result.video_path
        result.metadata["animator"] = animator.name
        result.metadata["animation_metadata"] = animation_result.metadata

        self._report_progress("Complete!", 1.0)
        return result

    async def _audio_to_video(
        self,
        request: GenerationRequest,
        result: GenerationResult,
        output_dir: Path,
        output_name: str,
    ) -> GenerationResult:
        if not request.audio_path:
            raise ValueError("Audio is required for audio_to_video mode")
        if not request.image_path:
            raise ValueError("Image is required for audio_to_video mode")

        self._report_progress("Processing audio...", 0.1)

        audio_path = Path(request.audio_path)
        if audio_path.suffix.lower() != ".wav":
            wav_path = output_dir / f"{output_name}_audio.wav"
            audio_path = convert_to_wav(audio_path, wav_path, sample_rate=16000)

        result.audio_path = audio_path

        scene_prompt = request.prompt
        if not scene_prompt and request.text and self._llm.is_available():
            self._report_progress("Generating scene description...", 0.2)
            scene_prompt = await self._llm.generate_scene_description(request.text[:100])

        self._report_progress("Generating video animation...", 0.3)
        result.status = GenerationStatus.GENERATING_VIDEO

        animator = self._animator_factory.get_animator(request.animator)
        video_path = output_dir / f"{output_name}.mp4"

        animation_result = animator.generate(
            image_path=request.image_path,
            audio_path=audio_path,
            output_path=video_path,
            prompt=scene_prompt,
        )

        result.video_path = animation_result.video_path
        result.metadata["animator"] = animator.name

        self._report_progress("Complete!", 1.0)
        return result

    async def _lip_sync(
        self,
        request: GenerationRequest,
        result: GenerationResult,
        output_dir: Path,
        output_name: str,
    ) -> GenerationResult:
        if not request.video_path:
            raise ValueError("Video is required for lip_sync mode")
        if not request.audio_path:
            raise ValueError("Audio is required for lip_sync mode")

        self._report_progress("Processing audio...", 0.1)

        audio_path = Path(request.audio_path)
        if audio_path.suffix.lower() != ".wav":
            wav_path = output_dir / f"{output_name}_audio.wav"
            audio_path = convert_to_wav(audio_path, wav_path, sample_rate=16000)

        result.audio_path = audio_path

        self._report_progress("Synchronizing lips...", 0.2)
        result.status = GenerationStatus.GENERATING_VIDEO

        animator = self._animator_factory.get_animator("latentsync")
        video_path = output_dir / f"{output_name}.mp4"

        animation_result = animator.generate(
            video_path=request.video_path,
            audio_path=audio_path,
            output_path=video_path,
        )

        result.video_path = animation_result.video_path
        result.metadata["animator"] = animator.name

        self._report_progress("Complete!", 1.0)
        return result

    def cleanup(self) -> None:
        if self._tts:
            self._tts.unload_model()
        if self._animator_factory:
            self._animator_factory.unload_all()

    async def __aenter__(self):
        await self.initialize()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
