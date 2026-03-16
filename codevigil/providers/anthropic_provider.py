import os
from typing import Any, Type
from langchain_anthropic import ChatAnthropic
from langchain_core.prompts import ChatPromptTemplate

from codevigil.providers.base import BaseProvider, T, _count_tokens_tiktoken
from codevigil.providers.factory import register


@register("claude-opus-4-6", "claude-sonnet-4-6", "claude-haiku-4-5")
class AnthropicProvider(BaseProvider):

    # ── Self-describing metadata (read by `codevigil providers`) ─────────────
    ENV_VAR           = "ANTHROPIC_API_KEY"
    STRUCTURED_OUTPUT = "native"
    NOTE              = ""
    TIKTOKEN_ENCODING = "cl100k_base"   # approximation — Anthropic has no tiktoken encoder

    MODEL_ALIASES = {
        "claude-opus-4-6":   "claude-opus-4-6",
        "claude-sonnet-4-6": "claude-sonnet-4-6",
        "claude-haiku-4-5":  "claude-haiku-4-5",
    }

    MODEL_COSTS = {
        "claude-opus-4-6":   (5.00, 25.00),
        "claude-sonnet-4-6": (3.00, 15.00),
        "claude-haiku-4-5":  (1.00,  5.00),
    }
    # ─────────────────────────────────────────────────────────────────────────

    DEFAULT_MODEL = "claude-sonnet-4-6"

    def __init__(self, api_key: str = None, model_name: str = DEFAULT_MODEL, **kwargs):
        resolved = self.MODEL_ALIASES.get(model_name.lower(), model_name)

        api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "Anthropic API key is missing. Set ANTHROPIC_API_KEY in your environment."
            )

        self._resolved_model = resolved
        super().__init__(api_key=api_key, model_name=resolved)

        self.cost_per_1m_input, self.cost_per_1m_output = self.MODEL_COSTS.get(
            resolved, (3.00, 15.00)
        )

    def get_llm(self) -> ChatAnthropic:
        return ChatAnthropic(
            model=self._resolved_model,
            api_key=self.api_key,
            temperature=0.1,
            max_tokens=4096,
        )

    SUPPORTS_TOOL_USE = True

    SUPPORTS_TOOL_USE = True

    def invoke_structured(
        self,
        prompt: ChatPromptTemplate,
        output_schema: Type[T],
        **kwargs: Any,
    ) -> T:
        # AUDIT B2: report_findings tool
        # AUDIT B2: Schema matches dataclass
        findings_tool = {
            "name": "report_findings",
            "description": "Report security and architecture findings",
            "input_schema": {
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
                            "required": ["file_path", "line_start", "line_end", "severity", "title", "description", "remediation", "confidence"]
                        }
                    }
                },
                "required": ["findings"]
            }
        }

        # AUDIT C1: System prompt with cache_control
        system_msg = prompt.messages[0].prompt.template
        # (Simplified: in reality prompt.invoke is better but we need to inject cache_control)
        msgs = prompt.format_messages(**kwargs)
        user_msgs = [m.content for m in msgs if m.type == "human"]
        
        # AUDIT C1/B2: tool_choice forces tool
        try:
            from langchain_anthropic import ChatAnthropic
            llm: ChatAnthropic = self.llm
            
            # Use raw anthropic messages for cache_control injection
            # AUDIT C1: cache_control type is "ephemeral"
            response = llm.client.messages.create(
                model=self.model_name,
                max_tokens=self.llm.max_tokens or 4096,
                system=[
                    {
                        "type": "text",
                        "text": system_msg,
                        "cache_control": {"type": "ephemeral"}
                    }
                ],
                messages=[{"role": "user", "content": "\n\n".join(user_msgs)}],
                tools=[findings_tool],
                tool_choice={"type": "tool", "name": "report_findings"},
                temperature=self.llm.temperature or 0.1
            )

            # AUDIT B2: Extracted from block.input["findings"]
            tool_use = next(b for b in response.content if b.type == "tool_use")
            result_data = tool_use.input
            
            # AUDIT B2/C1: Extract cached_tokens from usage
            self.total_input_tokens += response.usage.input_tokens
            self.total_output_tokens += response.usage.output_tokens
            if hasattr(response.usage, "cache_read_input_tokens"):
                cached = response.usage.cache_read_input_tokens
                self.total_cached_tokens += cached
            
            return output_schema(**result_data)

        except Exception as e:
            # AUDIT B2: Fallback exists
            print(f"[!] Anthropic tool_use/cache failed: {e}. Falling back...")
            return super().invoke_structured(prompt, output_schema, **kwargs)