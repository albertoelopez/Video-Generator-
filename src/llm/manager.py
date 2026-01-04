import logging
from typing import Optional, AsyncIterator

from src.llm.base import BaseLLM
from src.llm.groq_client import GroqLLM
from src.llm.ollama_client import OllamaLLM
from src.config import LLMConfig

logger = logging.getLogger(__name__)


class LLMManager:

    def __init__(self, config: LLMConfig):
        self.config = config
        self._primary: Optional[BaseLLM] = None
        self._fallback: Optional[BaseLLM] = None
        self._active: Optional[BaseLLM] = None

    def _create_client(self, provider: str) -> BaseLLM:
        if provider == "groq":
            return GroqLLM(
                model=self.config.groq.model,
                max_tokens=self.config.groq.max_tokens,
                temperature=self.config.groq.temperature,
            )
        elif provider == "ollama":
            return OllamaLLM(
                model=self.config.ollama.model,
                max_tokens=self.config.ollama.max_tokens,
                temperature=self.config.ollama.temperature,
                host=self.config.ollama.host,
            )
        else:
            raise ValueError(f"Unknown LLM provider: {provider}")

    async def initialize(self) -> None:
        self._primary = self._create_client(self.config.primary)
        self._fallback = self._create_client(self.config.fallback)

        if await self._primary.is_available():
            self._active = self._primary
            logger.info(f"Using primary LLM: {self.config.primary}")
        elif await self._fallback.is_available():
            self._active = self._fallback
            logger.info(f"Primary unavailable, using fallback LLM: {self.config.fallback}")
        else:
            logger.warning("No LLM available. Prompt enhancement disabled.")
            self._active = None

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> Optional[str]:
        if self._active is None:
            await self.initialize()

        if self._active is None:
            logger.warning("No LLM available, returning original prompt")
            return prompt

        try:
            return await self._active.generate(prompt, system_prompt, **kwargs)
        except Exception as e:
            logger.error(f"LLM generation failed: {e}")

            if self._active == self._primary and self._fallback:
                logger.info("Trying fallback LLM...")
                try:
                    if await self._fallback.is_available():
                        self._active = self._fallback
                        return await self._active.generate(prompt, system_prompt, **kwargs)
                except Exception as fallback_error:
                    logger.error(f"Fallback also failed: {fallback_error}")

            return prompt

    async def enhance_prompt(self, text: str) -> str:
        if self._active is None:
            await self.initialize()

        if self._active is None:
            return text

        system = self._active.get_prompt_enhancement_system()
        enhanced = await self.generate(text, system_prompt=system)
        return enhanced or text

    async def generate_scene_description(self, context: str) -> str:
        if self._active is None:
            await self.initialize()

        if self._active is None:
            return f"A person speaking about {context}"

        system = self._active.get_scene_description_system()
        description = await self.generate(context, system_prompt=system)
        return description or f"A person speaking about {context}"

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncIterator[str]:
        if self._active is None:
            await self.initialize()

        if self._active is None:
            yield prompt
            return

        async for chunk in self._active.generate_stream(prompt, system_prompt, **kwargs):
            yield chunk

    def is_available(self) -> bool:
        return self._active is not None
