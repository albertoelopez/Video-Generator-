from abc import ABC, abstractmethod
from typing import Optional, AsyncIterator


class BaseLLM(ABC):

    def __init__(self, model: str, max_tokens: int = 1024, temperature: float = 0.7):
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature

    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        pass

    @abstractmethod
    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncIterator[str]:
        pass

    @abstractmethod
    async def is_available(self) -> bool:
        pass

    def get_prompt_enhancement_system(self) -> str:
        return """You are an expert at enhancing text prompts for AI video generation.
Your task is to take a simple user prompt and enhance it to create more vivid,
natural-sounding speech that works well with lip-sync animation.

Guidelines:
- Keep the core message intact
- Add natural speech patterns (pauses indicated by "...", emphasis)
- Make the text sound conversational and engaging
- Keep it concise but expressive
- Do not add stage directions or non-speech content

Respond with ONLY the enhanced text, nothing else."""

    def get_scene_description_system(self) -> str:
        return """You are an expert at creating scene descriptions for AI video generation.
Given a context or topic, create a natural, descriptive prompt that will guide
the video animation model.

Guidelines:
- Describe the speaker's appearance and setting briefly
- Focus on mood and atmosphere
- Keep descriptions under 50 words
- Be specific but not overly detailed

Respond with ONLY the scene description, nothing else."""
