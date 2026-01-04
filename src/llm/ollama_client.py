import logging
from typing import Optional, AsyncIterator

from src.llm.base import BaseLLM

logger = logging.getLogger(__name__)


class OllamaLLM(BaseLLM):

    def __init__(
        self,
        model: str = "llama3.2",
        max_tokens: int = 1024,
        temperature: float = 0.7,
        host: str = "http://localhost:11434",
    ):
        super().__init__(model, max_tokens, temperature)
        self.host = host
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                from ollama import AsyncClient
                self._client = AsyncClient(host=self.host)
            except ImportError:
                logger.error("Ollama not installed. Run: pip install ollama")
                raise
        return self._client

    async def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> str:
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = await client.chat(
                model=self.model,
                messages=messages,
                options={
                    "num_predict": kwargs.get("max_tokens", self.max_tokens),
                    "temperature": kwargs.get("temperature", self.temperature),
                },
            )
            return response["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            raise

    async def generate_stream(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        **kwargs
    ) -> AsyncIterator[str]:
        client = self._get_client()

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            stream = await client.chat(
                model=self.model,
                messages=messages,
                options={
                    "num_predict": kwargs.get("max_tokens", self.max_tokens),
                    "temperature": kwargs.get("temperature", self.temperature),
                },
                stream=True,
            )
            async for chunk in stream:
                if chunk.get("message", {}).get("content"):
                    yield chunk["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama streaming error: {e}")
            raise

    async def is_available(self) -> bool:
        try:
            client = self._get_client()
            models = await client.list()
            available_models = [m.get("name", m.get("model", "")) for m in models.get("models", [])]

            model_base = self.model.split(":")[0]
            for available in available_models:
                if model_base in available:
                    return True

            logger.warning(f"Model {self.model} not found. Available: {available_models}")
            return False
        except Exception as e:
            logger.warning(f"Ollama not available: {e}")
            return False
