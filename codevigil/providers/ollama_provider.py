import os
from langchain_ollama import ChatOllama

from codevigil.providers.base import BaseProvider
from codevigil.providers.factory import register


@register("llama", "llama3", "mistral", "phi", "codestral")
class OllamaProvider(BaseProvider):

    # ── Self-describing metadata (read by `codevigil providers`) ─────────────
    ENV_VAR           = "None (local)"
    STRUCTURED_OUTPUT = "repair"
    NOTE              = "Requires: ollama serve"
    TIKTOKEN_ENCODING = "cl100k_base"

    MODEL_ALIASES = {
        "llama":     "llama3",
        "llama3":    "llama3",
        "mistral":   "mistral",
        "phi":       "phi3",
        "codestral": "codestral",
    }

    MODEL_COSTS = {}   # local — all $0
    # ─────────────────────────────────────────────────────────────────────────

    DEFAULT_HOST = "http://localhost:11434"

    def __init__(self, api_key: str = None, model_name: str = "ollama", **kwargs):
        resolved = self.MODEL_ALIASES.get(model_name.lower(), model_name)
        self._host           = os.getenv("OLLAMA_HOST", self.DEFAULT_HOST)
        self._resolved_model = resolved

        super().__init__(api_key=None, model_name=resolved)
        self.cost_per_1m_input  = 0.0
        self.cost_per_1m_output = 0.0

    def get_llm(self) -> ChatOllama:
        return ChatOllama(
            model=self._resolved_model,
            base_url=self._host,
            temperature=0.1,
            num_predict=4096,
        )