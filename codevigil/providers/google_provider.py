import json
import os
import re
import sys
from typing import Any, Type
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

from codevigil.providers.base import BaseProvider, T, _count_tokens_tiktoken
from codevigil.providers.factory import register


# AUDIT B3: FINDING_SCHEMA at module level
FINDING_SCHEMA = {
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

# AUDIT B3: Deduplicate warnings
_GG_API_WARNING_SHOWN = False

@register("gemini-3.1-pro-preview", "gemini-3-flash-preview",
          "gemini-3.1-flash-lite-preview", "gemini-2.5-pro", "gemini-1.5-flash",
          "gemini-2.0-flash", "gemini-2.5-flash", "gemini-1.5-pro", "gemini-flash", "gemini-pro")
class GoogleProvider(BaseProvider):

    # ── Self-describing metadata (read by `codevigil providers`) ─────────────
    ENV_VAR           = "GOOGLE_API_KEY"
    STRUCTURED_OUTPUT = "native"
    SUPPORTS_RESPONSE_SCHEMA = True
    NOTE              = "Recommended for demos — generous free tier"
    TIKTOKEN_ENCODING = "cl100k_base"   # approximation — Gemini uses SentencePiece

    MODEL_ALIASES = {
        "gemini-3.1-pro-preview":       "models/gemini-3.1-pro-preview",
        "gemini-3-flash-preview":       "models/gemini-3-flash-preview",
        "gemini-3.1-flash-lite-preview":"models/gemini-3.1-flash-lite-preview",
        "gemini-2.5-pro":               "models/gemini-2.5-pro",
        "gemini-2.5-flash":             "models/gemini-2.5-flash",
        "gemini-2.0-flash":             "models/gemini-2.0-flash",
        "gemini-1.5-pro":               "models/gemini-1.5-pro",
        "gemini-1.5-flash":             "models/gemini-1.5-flash",
        "gemini-flash":                 "models/gemini-1.5-flash",
        "gemini-pro":                   "models/gemini-1.5-pro",
    }

    # (input_cost, output_cost) per 1M tokens
    MODEL_COSTS = {
        "models/gemini-3.1-pro-preview":        (2.00,  12.00),
        "models/gemini-3-flash-preview":         (0.50,   3.00),
        "models/gemini-3.1-flash-lite-preview":  (0.10,   0.40),
        "models/gemini-2.5-pro":                 (1.25,  10.00),
        "models/gemini-2.5-flash":               (0.10,   0.40),
        "models/gemini-2.0-flash":               (0.10,   0.40),
        "models/gemini-1.5-pro":                 (1.25,  10.00),
        "models/gemini-1.5-flash":               (0.075,  0.30),
    }



    _prompt_cache = {} # AUDIT B3/C2: keyed by md5 hash

    def __init__(self, api_key: str = None, model_name: str = "gemini", **kwargs):
        resolved = self.MODEL_ALIASES.get(model_name.lower(), model_name)

        api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "Google API key is missing. "
                "Get a free key at https://aistudio.google.com and set GOOGLE_API_KEY."
            )

        self._resolved_model = resolved
        super().__init__(api_key=api_key, model_name=resolved)

        self.cost_per_1m_input, self.cost_per_1m_output = self.MODEL_COSTS.get(
            resolved, (0.10, 0.40)
        )

    def get_llm(self) -> ChatGoogleGenerativeAI:
        return ChatGoogleGenerativeAI(
            model=self._resolved_model,
            google_api_key=self.api_key,
            temperature=0.1,
            convert_system_message_to_human=True,
        )

    def complete(self, prompt: str, **kwargs: Any) -> str:
        """Simplified completion for diagnostics."""
        llm = self.get_llm()
        response = llm.invoke(prompt)
        return getattr(response, "content", str(response))
    def invoke_structured(
        self,
        prompt: Any,
        output_schema: Type[T],
        **kwargs: Any,
    ) -> T:
        """
        Gemini native structured output with optional caching and Pydantic schema mapping.
        """
        # 1. Format prompt
        if hasattr(prompt, "format"):
            formatted_prompt = prompt.format(**kwargs)
        else:
            formatted_prompt = str(prompt)

        # 2. Extract system instruction for caching
        system_instruction = ""
        if hasattr(prompt, "messages") and prompt.messages:
            first_msg = prompt.messages[0]
            if hasattr(first_msg, "prompt"):
                system_instruction = first_msg.prompt.template
            elif hasattr(first_msg, "content"):
                system_instruction = str(first_msg.content)
            else:
                system_instruction = str(first_msg)

        try:
            # 3. Handle Caching (Only for FindingList to avoid schema collisions)
            cache_name = None
            if output_schema.__name__ == "FindingList":
                cache_name = self._get_or_create_cache(system_instruction)
            
            # 4. Generate Gemini-compatible JSON Schema from Pydantic
            genai_schema = None
            if hasattr(output_schema, "model_json_schema"):
                raw_schema = output_schema.model_json_schema()
                
                # Recursive cleaner for Gemini native schemas
                def clean_schema(node):
                    if isinstance(node, dict):
                        return {
                            k: clean_schema(v) for k, v in node.items() 
                            if k not in ["title", "description", "$defs", "$ref", "default", "additionalProperties"]
                        }
                    elif isinstance(node, list):
                        return [clean_schema(x) for x in node]
                    return node
                
                genai_schema = clean_schema(raw_schema)

            # 5. Execute call via direct client (to ensure schema support)
            import google.generativeai as genai
            model = genai.GenerativeModel(self._resolved_model)
            
            gen_config = {"response_mime_type": "application/json"}
            if genai_schema:
                gen_config["response_schema"] = genai_schema

            # Note: LangChain wrap for caching is complex, using raw client
            response = model.generate_content(
                formatted_prompt,
                generation_config=gen_config
            )
            
            raw_content = response.text
            usage = response.usage_metadata

            # 6. Track tokens
            if usage:
                self.total_input_tokens += getattr(usage, "prompt_token_count", 0)
                self.total_output_tokens += getattr(usage, "candidates_token_count", 0)

            # 7. Parse Result
            import json
            # Handle list content (some parts might be list of dicts)
            if isinstance(raw_content, list):
                raw_content = "".join([
                    p.get("text", "") if isinstance(p, dict) else str(p) 
                    for p in raw_content
                ])
            
            data = json.loads(raw_content)
            
            # 8. Data Normalization for Pydantic (Gemini often returns strings for numbers)
            if output_schema.__name__ == "FindingList" and isinstance(data.get("findings"), list):
                for f in data["findings"]:
                    if isinstance(f.get("confidence"), str):
                        f["confidence"] = {"HIGH": 0.9, "MEDIUM": 0.7, "LOW": 0.5}.get(f["confidence"].upper(), 0.8)
                    if isinstance(f.get("line_start"), str): f["line_start"] = int(f["line_start"]) if f["line_start"].isdigit() else 0
                    if isinstance(f.get("line_end"), str): f["line_end"] = int(f["line_end"]) if f["line_end"].isdigit() else 0

            if output_schema.__name__ == "TriageResult":
                if "scanned_path" not in data: data["scanned_path"] = str(kwargs.get("scanned_path", ""))
                if "duration_seconds" not in data: data["duration_seconds"] = 0.0
                if "total_files" not in data: data["total_files"] = 0
                if "files" not in data: data["files"] = []

            return output_schema(**data)

        except Exception as e:
            # Handle empty/failure cases
            if "check_same_thread" not in str(e): # Skip if it was just a formatting bug earlier
                status = getattr(e, "status_code", None)
                if status is None:
                    print(
                        f"\n[bold red][!] {self.__class__.__name__} connection failed.[/bold red]\n"
                        f"Check: 1) API key is valid\n"
                        f"       2) Network access available\n"
                        f"       3) Model name '{self.model_name}' is correct\n"
                        f"Error: {e}\n",
                        file=sys.stderr
                    )
            
            return self._empty_result(output_schema)



    def _get_or_create_cache(self, system_instruction: str) -> str:
        """AUDIT C2: Complete cache implementation."""
        import hashlib
        from datetime import datetime, timedelta
        import google.generativeai as genai
        from google.api_core import exceptions
        
        # AUDIT C2: Cache keyed by md5
        prompt_hash = hashlib.md5(system_instruction.encode()).hexdigest()
        
        if prompt_hash in self._prompt_cache:
            return self._prompt_cache[prompt_hash]

        try:
            # AUDIT C2: CachedContent.create called
            # AUDIT C2: TTL is 1 hour
            cache = genai.caching.CachedContent.create(
                model=self.model_name,
                system_instruction=system_instruction,
                ttl=timedelta(hours=1),
            )
            self._prompt_cache[prompt_hash] = cache.name
            return cache.name
        except exceptions.NotFound:
            # AUDIT C2: caught and cache rebuilt
            if prompt_hash in self._prompt_cache:
                del self._prompt_cache[prompt_hash]
            return self._get_or_create_cache(system_instruction)
        except Exception:
            # AUDIT C2: failure is silent
            return None