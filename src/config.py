import os
from pathlib import Path
from typing import Optional, Literal
from functools import lru_cache

import yaml
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings


class TTSChatterboxConfig(BaseModel):
    model_path: str = "./models/chatterbox"
    device: str = "cuda"
    sample_rate: int = 24000
    emotion_exaggeration: float = 1.0


class TTSConfig(BaseModel):
    engine: Literal["chatterbox"] = "chatterbox"
    chatterbox: TTSChatterboxConfig = Field(default_factory=TTSChatterboxConfig)


class GroqConfig(BaseModel):
    model: str = "llama-3.3-70b-versatile"
    max_tokens: int = 1024
    temperature: float = 0.7


class OllamaConfig(BaseModel):
    model: str = "llama3.2"
    host: str = "http://localhost:11434"
    max_tokens: int = 1024
    temperature: float = 0.7


class LLMConfig(BaseModel):
    primary: Literal["groq", "ollama"] = "groq"
    fallback: Literal["groq", "ollama"] = "ollama"
    groq: GroqConfig = Field(default_factory=GroqConfig)
    ollama: OllamaConfig = Field(default_factory=OllamaConfig)


class EchoMimicV3Config(BaseModel):
    model_path: str = "./models/echomimic_v3"
    guidance_scale: float = 4.5
    audio_guidance_scale: float = 2.9
    num_inference_steps: int = 20
    fps: int = 25
    width: int = 768
    height: int = 768
    enable_teacache: bool = True
    teacache_threshold: float = 0.05


class LatentSyncConfig(BaseModel):
    model_path: str = "./models/latentsync"
    version: str = "1.6"
    inference_steps: int = 20
    guidance_scale: float = 1.5
    width: int = 512
    height: int = 512
    enable_deepcache: bool = True
    cache_interval: int = 3


class Hallo3Config(BaseModel):
    model_path: str = "./models/hallo3"
    sampling_fps: int = 25
    sampling_num_frames: int = 13
    width: int = 480
    height: int = 720


class AnimationConfig(BaseModel):
    default_engine: Literal["echomimic_v3", "latentsync", "hallo3"] = "latentsync"
    echomimic_v3: EchoMimicV3Config = Field(default_factory=EchoMimicV3Config)
    latentsync: LatentSyncConfig = Field(default_factory=LatentSyncConfig)
    hallo3: Hallo3Config = Field(default_factory=Hallo3Config)


class PipelineConfig(BaseModel):
    max_video_length: int = 60
    audio_sample_rate: int = 16000
    video_fps: int = 25
    video_codec: str = "libx264"
    audio_codec: str = "aac"
    quality_preset: str = "medium"


class WebConfig(BaseModel):
    host: str = "0.0.0.0"
    port: int = 7860
    share: bool = False
    max_queue: int = 10


class AppConfig(BaseModel):
    name: str = "AI Video Generator"
    version: str = "0.1.0"
    output_dir: str = "./outputs"
    temp_dir: str = "./temp"
    device: str = "cuda"
    dtype: str = "float16"


class Config(BaseSettings):
    app: AppConfig = Field(default_factory=AppConfig)
    tts: TTSConfig = Field(default_factory=TTSConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    animation: AnimationConfig = Field(default_factory=AnimationConfig)
    pipeline: PipelineConfig = Field(default_factory=PipelineConfig)
    web: WebConfig = Field(default_factory=WebConfig)

    class Config:
        env_prefix = "VIDEOGEN_"
        env_nested_delimiter = "__"

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Config":
        path = Path(path)
        if not path.exists():
            return cls()
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data) if data else cls()


@lru_cache()
def get_config(config_path: Optional[str] = None) -> Config:
    if config_path:
        return Config.from_yaml(config_path)

    default_paths = [
        Path("./configs/default.yaml"),
        Path("./config.yaml"),
        Path.home() / ".config" / "videogen" / "config.yaml",
    ]

    for path in default_paths:
        if path.exists():
            return Config.from_yaml(path)

    return Config()
