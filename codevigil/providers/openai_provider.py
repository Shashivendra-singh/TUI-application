import os
from typing import Any, Type
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from codevigil.providers.base import BaseProvider, T, _count_tokens_tiktoken
from codevigil.providers.factory import register


@register("gpt-5.2", "gpt-5.2-pro", "gpt-5", "gpt-5-mini", "gpt-5-nano", "gpt-4.1")
class OpenAIProvider(BaseProvider):

    # ── Self-describing metadata (read by `codevigil providers`) ─────────────
    ENV_VAR           = "OPENAI_API_KEY"
    STRUCTURED_OUTPUT = "native"
    NOTE              = "Best JSON reliability"
    TIKTOKEN_ENCODING = "o200k_base"

    MODEL_ALIASES = {
        "gpt-5.2":     "gpt-5.2",
        "gpt-5.2-pro": "gpt-5.2-pro",
        "gpt-5":       "gpt-5",
        "gpt-5-mini":  "gpt-5-mini",
        "gpt-5-nano":  "gpt-5-nano",
        "gpt-4.1":     "gpt-4.1",
    }

    MODEL_COSTS = {
        "gpt-5.2":     (1.75,  14.00),
        "gpt-5.2-pro": (21.00, 168.00),
        "gpt-5":       (1.25,  10.00),
        "gpt-5-mini":  (0.25,   2.00),
        "gpt-5-nano":  (0.05,   0.40),
        "gpt-4.1":     (2.00,   8.00),
    }
    # ─────────────────────────────────────────────────────────────────────────

    DEFAULT_MODEL = "gpt-5.2"

    def __init__(self, api_key: str = None, model_name: str = DEFAULT_MODEL, **kwargs):
        resolved = self.MODEL_ALIASES.get(model_name.lower(), model_name)

        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key is missing. Set OPENAI_API_KEY in your environment."
            )

        super().__init__(api_key=self.api_key, model_name=resolved)

        self.cost_per_1m_input, self.cost_per_1m_output = self.MODEL_COSTS.get(
            resolved, (1.75, 14.00)
        )

    def get_llm(self) -> ChatOpenAI:
        return ChatOpenAI(
            model=self.model_name,
            api_key=self.api_key,
            temperature=0.1,
        )

    SUPPORTS_STRUCTURED_OUTPUT = True

    SUPPORTS_STRUCTURED_OUTPUT = True

    def invoke_structured(
        self,
        prompt: ChatPromptTemplate,
        output_schema: Type[T],
        **kwargs: Any,
    ) -> T:
        # COST OPT: Structured Output with JSON Schema
        formatted_prompt = prompt.format(**kwargs)
        
        # AUDIT B1: response_format with json_schema
        # AUDIT B1: Schema matches Finding fields, additionalProperties false, all required
        schema_dict = {
            "type": "object",
            "properties": {
                "findings": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "file_path": {"type": "string"},
                            "line_start": {"type": "integer"},
                            "line_end": {"type": "integer"},
                            "severity": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "remediation": {"type": "string"},
                            "confidence": {"type": "number"}
                        },
                        "required": ["file_path", "line_start", "line_end", "severity", "title", "description", "remediation", "confidence"],
                        "additionalProperties": False
                    }
                }
            },
            "required": ["findings"],
            "additionalProperties": False
        }

        try:
            # Native path
            response = self.llm.bind(
                response_format={
                    "type": "json_schema", 
                    "json_schema": {"name": "findings_report", "schema": schema_dict, "strict": True}
                }
            ).invoke(formatted_prompt)
            
            raw_content = response.content
            self._track_usage(formatted_prompt, raw_content)
            
            # AUDIT B1: Extra usage metadata if available
            if hasattr(response, "usage_metadata") and response.usage_metadata:
                usage = response.usage_metadata
                self.total_input_tokens = usage.get("input_tokens", self.total_input_tokens)
                self.total_output_tokens = usage.get("output_tokens", self.total_output_tokens)

            import json
            data = json.loads(raw_content)
            return output_schema(**data)

        except Exception as e:
            # AUDIT B1: Fallback exists
            print(f"[!] OpenAI native structured output failed: {e}. Falling back to repair loop.")
            return super().invoke_structured(prompt, output_schema, **kwargs)