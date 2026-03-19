import logging
from typing import Callable, Protocol

from anyio import to_thread
from google import genai
from openai import AsyncOpenAI, OpenAIError

logger = logging.getLogger(__name__)


class DreamAnalysisService(Protocol):
    @property
    def provider(self) -> str: ...

    @property
    def model(self) -> str: ...

    @property
    def prompt(self) -> str: ...

    async def analyze(self, user_input: str) -> str: ...


class OpenAIDreamAnalysisService:
    def __init__(self, client: AsyncOpenAI, model: str, prompt_provider: Callable[[], str]) -> None:
        self._client = client
        self._model = model
        self._prompt_provider = prompt_provider

    @property
    def model(self) -> str:
        return self._model

    @property
    def provider(self) -> str:
        return "openai"

    @property
    def prompt(self) -> str:
        return self._prompt_provider()

    async def analyze(self, user_input: str) -> str:
        try:
            response = await self._client.responses.create(
                model=self._model,
                input=[
                    {"role": "system", "content": self.prompt},
                    {"role": "user", "content": user_input},
                ],
            )
        except OpenAIError:
            logger.exception("OpenAI request failed")
            raise

        output = response.output_text.strip()
        if not output:
            logger.error("OpenAI response did not contain output text")
            raise RuntimeError("Model returned an empty response.")
        return output


class GeminiDreamAnalysisService:
    def __init__(self, client: genai.Client, model: str, prompt_provider: Callable[[], str]) -> None:
        self._client = client
        self._model = model
        self._prompt_provider = prompt_provider

    @property
    def model(self) -> str:
        return self._model

    @property
    def provider(self) -> str:
        return "gemini"

    @property
    def prompt(self) -> str:
        return self._prompt_provider()

    async def analyze(self, user_input: str) -> str:
        prompt = f"{self.prompt}\n\nDream description:\n{user_input}"

        try:
            response = await to_thread.run_sync(
                lambda: self._client.models.generate_content(
                    model=self._model,
                    contents=prompt,
                )
            )
        except Exception:
            logger.exception("Gemini request failed")
            raise RuntimeError("Gemini request failed")

        output = (response.text or "").strip()
        if not output:
            logger.error("Gemini response did not contain output text")
            raise RuntimeError("Model returned an empty response.")
        return output
