"""
engines/diagram_engine.py — AI-powered Mermaid Sequence Diagram generator.

Generates a Mermaid sequence diagram for PRs that modify API routes,
cross-module function calls, or other architectural flows. The diagram
is embedded in the GitHub PR summary comment as a Mermaid code block,
which GitHub renders natively.

Token optimization:
  - Only fires when at least one chunk has risk_score >= 4.0 OR
    the file list contains API route files (by name pattern).
  - max_tokens=512, temperature=0.0 — output is the Mermaid block only.
  - Returns None if the PR is too simple to diagram (no AI call made).
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional

from codevigil.plugins.pr_reviewer.engines.base import FileChunk, PRContext

logger = logging.getLogger(__name__)

# Filename patterns that indicate API surface area
_API_ROUTE_PATTERNS = re.compile(
    r"(routes?|views?|controllers?|handlers?|endpoints?|api|graphql|resolvers?)\.(py|ts|js|tsx|jsx)$",
    re.IGNORECASE,
)

# Minimum risk score for a chunk to trigger diagram generation
DIAGRAM_RISK_THRESHOLD = 4.0

# Prompt for the diagram LLM call
_SYSTEM_PROMPT = """You are an expert software architect.
Your task: generate a concise Mermaid sequence diagram that shows the
main interaction flows introduced or modified by the PR diff below.

Rules:
1. Output ONLY the Mermaid code block, starting with ```mermaid and ending with ```.
2. Use sequenceDiagram format.
3. Include only the key actors (services, functions, databases) visible in the diff.
4. Maximum 12 sequence steps — keep it focused.
5. Use short, readable labels.
6. If no meaningful flow can be determined, output ONLY the word: SKIP

Example output format:
```mermaid
sequenceDiagram
    Client->>API: POST /login
    API->>AuthService: validate(user, password)
    AuthService->>DB: query users
    DB-->>AuthService: user record
    AuthService-->>API: JWT token
    API-->>Client: 200 OK + token
```"""


class DiagramEngine:
    """
    Generates Mermaid sequence diagrams for architectural PR changes.

    Usage::

        engine = DiagramEngine(ai_client=ai_client)
        diagram = engine.generate(chunks, context)
        if diagram:
            # embed in PR comment
    """

    def __init__(self, ai_client=None):
        """
        Parameters
        ----------
        ai_client : AIRequestClient or any LangChain-compatible LLM
            LLM client used for diagram generation. If None, diagram
            generation is disabled.
        """
        self.ai_client = ai_client

    def should_generate(self, chunks: List[FileChunk]) -> tuple[bool, str]:
        """
        Determine whether to generate a diagram for this PR.

        Returns (should_generate: bool, reason: str)

        Triggers if:
        1. Any chunk has risk_score >= DIAGRAM_RISK_THRESHOLD, OR
        2. Any changed file matches the API route name pattern.

        This keeps diagram generation token-free for trivial PRs.
        """
        if not self.ai_client:
            return False, "no AI client"

        # Check for API route files
        for chunk in chunks:
            if _API_ROUTE_PATTERNS.search(chunk.file_path):
                return True, f"API route file detected: {chunk.file_path}"

        # Check for high-risk chunks
        high_risk = [c for c in chunks if c.risk_score >= DIAGRAM_RISK_THRESHOLD]
        if high_risk:
            return True, (
                f"{len(high_risk)} chunk(s) with risk_score >= {DIAGRAM_RISK_THRESHOLD}"
            )

        return False, "no architectural changes detected"

    def generate(self, chunks: List[FileChunk], context: PRContext) -> Optional[str]:
        """
        Generate a Mermaid sequence diagram for the PR.

        Parameters
        ----------
        chunks : List[FileChunk]
            Diff chunks from the review pipeline.
        context : PRContext
            PR metadata.

        Returns
        -------
        str or None
            A Mermaid code block string (```mermaid ... ```) ready to embed,
            or None if generation was skipped or produced nothing useful.
        """
        should, reason = self.should_generate(chunks)
        if not should:
            logger.debug("Skipping diagram generation: %s", reason)
            return None

        logger.info("Generating sequence diagram (%s)", reason)

        # Build the prompt — include file paths + high-risk diff content only
        diff_summary = self._build_diff_summary(chunks, context)
        prompt = f"{_SYSTEM_PROMPT}\n\nPR: {context.pr_title}\n\n{diff_summary}"

        try:
            raw = self._call_ai(prompt)
            if not raw or raw.strip().upper() == "SKIP":
                logger.info("Diagram engine returned SKIP — no diagram embedded")
                return None

            diagram = self._extract_mermaid_block(raw)
            if diagram:
                logger.info("Sequence diagram generated successfully")
            else:
                logger.warning("Could not extract Mermaid block from AI response")
            return diagram

        except Exception as exc:
            logger.warning("Diagram generation failed: %s", exc)
            return None

    def _build_diff_summary(self, chunks: List[FileChunk], context: PRContext) -> str:
        """Build a compact diff summary to keep the prompt within token limits."""
        lines = [
            f"Files changed: {', '.join(set(c.file_path for c in chunks))}",
            "",
        ]

        # Include diff content only for high-risk or API chunks (budget: 1500 chars total)
        budget = 1500
        for chunk in sorted(chunks, key=lambda c: -c.risk_score):
            if budget <= 0:
                break
            snippet = chunk.diff_content[:min(300, budget)]
            lines.append(f"--- {chunk.file_path} ---")
            lines.append(snippet)
            budget -= len(snippet)

        return "\n".join(lines)

    def _call_ai(self, prompt: str) -> str:
        """Call the AI client with diagram-specific token settings."""
        # Use the ai_client's LLM directly with constrained token settings
        llm = self.ai_client._get_llm()
        try:
            # Bind diagram-specific settings: low tokens, zero temperature
            constrained_llm = llm.bind(max_tokens=512, temperature=0.0)
            response = constrained_llm.invoke(prompt)
        except Exception:
            # Fallback: use default settings
            response = llm.invoke(prompt)

        return response.content if hasattr(response, "content") else str(response)

    def _extract_mermaid_block(self, raw: str) -> Optional[str]:
        """
        Extract the Mermaid code block from AI response.
        Returns the full ```mermaid ... ``` block, or None.
        """
        # Match ```mermaid ... ``` block
        match = re.search(r"```mermaid\s*([\s\S]*?)```", raw, re.IGNORECASE)
        if not match:
            return None

        diagram_content = match.group(1).strip()
        if not diagram_content or len(diagram_content) < 10:
            return None

        # Validate it has sequenceDiagram keyword
        if "sequenceDiagram" not in diagram_content:
            logger.warning("Diagram does not contain sequenceDiagram — skipping")
            return None

        return f"```mermaid\n{diagram_content}\n```"
