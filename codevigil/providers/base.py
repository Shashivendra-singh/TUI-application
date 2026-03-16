import json
import re
from abc import ABC, abstractmethod
from typing import Type, TypeVar, Any
from pydantic import BaseModel, ValidationError
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import PydanticOutputParser

T = TypeVar('T', bound=BaseModel)


def _count_tokens_tiktoken(text: str, encoding_name: str = "cl100k_base") -> int:
    """
    Counts tokens using tiktoken.
    Falls back to character heuristic only if tiktoken is unavailable.
    """
    try:
        import tiktoken
        enc = tiktoken.get_encoding(encoding_name)
        return len(enc.encode(text))
    except Exception:
        return len(text) // 4


class BaseProvider(ABC):
    """
    Strategy interface for all LLM providers.

    Every concrete subclass MUST declare these class-level attributes so the
    `providers` CLI command can introspect the registry without any hardcoding:

        ENV_VAR          — environment variable name for the API key
        STRUCTURED_OUTPUT — "native" | "repair"
        NOTE             — one-line description shown in the providers table
        MODEL_ALIASES    — dict of cli_alias → resolved_model_name
        MODEL_COSTS      — dict of resolved_model_name → (input_$/1M, output_$/1M)
        TIKTOKEN_ENCODING — tiktoken encoding name used for token estimation
    """

    # ── Self-describing class attributes (subclasses override these) ─────────
    ENV_VAR:           str  = ""
    STRUCTURED_OUTPUT: str  = "repair"   # "native" or "repair"
    SUPPORTS_STRUCTURED_OUTPUT: bool = False
    SUPPORTS_TOOL_USE:         bool = False
    SUPPORTS_RESPONSE_SCHEMA:   bool = False
    NOTE:              str  = ""
    MODEL_ALIASES:     dict = {}
    MODEL_COSTS:       dict = {}
    TIKTOKEN_ENCODING: str  = "cl100k_base"
    # ─────────────────────────────────────────────────────────────────────────

    def __init__(self, api_key: str = None, model_name: str = None):
        self.api_key = api_key
        self.model_name = model_name
        self.llm: BaseChatModel = self.get_llm()
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cached_tokens = 0
        self.cost_per_1m_input = 0.0
        self.cost_per_1m_output = 0.0

    @abstractmethod
    def get_llm(self) -> BaseChatModel:
        pass

    def invoke_structured(
        self,
        prompt: ChatPromptTemplate,
        output_schema: Type[T],
        **kwargs: Any,
    ) -> T:
        parser = PydanticOutputParser(pydantic_object=output_schema)

        safe_kwargs = {
            k: v.replace("{", "{{").replace("}", "}}") if isinstance(v, str) else v
            for k, v in kwargs.items()
        }

        formatted_prompt = prompt.invoke(safe_kwargs)
        formatted_prompt.messages[-1].content += (
            f"\n\nCRITICAL INSTRUCTION: Return ONLY valid JSON — no prose, no markdown fences.\n"
            f"{parser.get_format_instructions()}"
        )

        # ---------- Pass 1 ----------
        try:
            response = self.llm.invoke(formatted_prompt)
            raw_content = getattr(response, "content", str(response))
            self._track_usage(formatted_prompt.to_string(), raw_content)
            clean_json = self._extract_json(raw_content)
            return parser.parse(clean_json)

        except (ValidationError, json.JSONDecodeError, Exception) as first_error:
            broken_output = locals().get("clean_json", str(first_error))

        # ---------- Pass 2: Repair ----------
        try:
            repair_content = (
                f"Your previous JSON response could not be parsed.\n\n"
                f"Parse error: {first_error}\n\n"
                f"Your broken output was:\n{broken_output}\n\n"
                f"Return ONLY the corrected valid JSON. No explanation, no markdown."
            )
            repair_response = self.llm.invoke(repair_content)
            repair_raw = getattr(repair_response, "content", str(repair_response))
            self._track_usage(repair_content, repair_raw)
            clean_repair = self._extract_json(repair_raw)
            return parser.parse(clean_repair)

        except Exception:
            return self._empty_result(output_schema)

    # ------------------------------------------------------------------
    # Token tracking
    # ------------------------------------------------------------------

    def _track_usage(self, prompt_text: str, response_text: str) -> None:
        self.total_input_tokens  += _count_tokens_tiktoken(prompt_text,  self.TIKTOKEN_ENCODING)
        self.total_output_tokens += _count_tokens_tiktoken(response_text, self.TIKTOKEN_ENCODING)

    def get_session_cost(self) -> float:
        input_cost  = (self.total_input_tokens  / 1_000_000) * self.cost_per_1m_input
        output_cost = (self.total_output_tokens / 1_000_000) * self.cost_per_1m_output
        return input_cost + output_cost

    def get_token_summary(self) -> dict:
        return {
            "input_tokens":   self.total_input_tokens,
            "output_tokens":  self.total_output_tokens,
            "total_tokens":   self.total_input_tokens + self.total_output_tokens,
            "estimated_cost": self.get_session_cost(),
            "encoding":       self.TIKTOKEN_ENCODING,
        }

    # ------------------------------------------------------------------
    # Shared utilities
    # ------------------------------------------------------------------

    def _extract_json(self, raw_text: str) -> str:
        text = re.sub(r"<think>.*?</think>", "", raw_text, flags=re.DOTALL)
        json_block = re.search(r"```(?:json)?\s*(.*?)\s*```", text, flags=re.DOTALL)
        if json_block:
            return json_block.group(1).strip()
        obj_match = re.search(r"(\{.*\})", text, flags=re.DOTALL)
        if obj_match:
            return obj_match.group(1).strip()
        return text.strip()

    @staticmethod
    def _empty_result(output_schema: Type[T]) -> T:
        name = output_schema.__name__
        if name == "FindingList":
            return output_schema(findings=[])
        if name == "SummaryOutput":
            return output_schema(
                purpose="Summary unavailable — model did not return valid output.",
                key_functions=[],
            )
        if name == "RequirementList":
            return output_schema(requirements=[])
        if name == "VerificationResult":
            return output_schema(
                requirement_id=-1,
                status="PARTIAL",
                justification="Verification unavailable — model did not return valid output.",
                evidence_files=[],
            )
        if name == "TriageResult":
            # For triage, if we fail, we should probably default to NO files 
            # so we don't spam if something is fundamentally broken, 
            # but orchestrator will fallback to ALL files if an exception is raised.
            return output_schema(
                scanned_path="",
                files=[],
                duration_seconds=0.0,
                total_files=0
            )
        try:
            return output_schema()
        except Exception:
            return None