from pathlib import Path
from threading import Lock

from app.prompts import DEFAULT_SYSTEM_PROMPT


class PromptStore:
    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)
        self._lock = Lock()
        self._prompt = self._load_prompt()

    def get_prompt(self) -> str:
        with self._lock:
            return self._prompt

    def update_prompt(self, prompt: str) -> str:
        normalized = prompt.strip()
        if not normalized:
            raise ValueError("System prompt cannot be empty.")

        with self._lock:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(normalized + "\n", encoding="utf-8")
            self._prompt = normalized
            return self._prompt

    def _load_prompt(self) -> str:
        if not self._path.exists():
            return DEFAULT_SYSTEM_PROMPT

        prompt = self._path.read_text(encoding="utf-8").strip()
        return prompt or DEFAULT_SYSTEM_PROMPT
