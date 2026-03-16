from pydantic import BaseModel, Field
from typing import List, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, UTC

# --- PHASE 2: Mapper Schemas ---

class ModuleSummary(BaseModel):
    file_path: str
    purpose: str = Field(description="High-level description of what this file does")
    key_functions: List[str] = Field(description="List of core functions and their responsibilities")
    dependant_count: int = 0

# --- PHASE 3: Analysis Chain Schemas ---

class Finding(BaseModel):
    file_path: str = Field(description="Absolute path to the file")
    line_start: int = Field(description="Starting line of the issue")
    line_end: int = Field(description="Ending line of the issue")
    severity: str = Field(description="Must be: CRITICAL, HIGH, MEDIUM, or LOW")
    title: str = Field(description="Short summary of the issue")
    description: str = Field(description="Detailed explanation")
    remediation: str = Field(description="Actionable fix or suggestion")
    category: str = Field(description="e.g. Security, Performance", default="General")
    impact_scope: str = Field(description="What is affected", default="Function")
    agent: str = Field(description="Name of the agent that found it", default="System")

    confidence: float = Field(description="0.0 to 1.0")
    is_consolidated: bool = False
    contested: bool = False
    consolidated_agents: List[str] = []

class FindingList(BaseModel):
    findings: List[Finding]

# --- PHASE 4: BRD Verifier Schemas ---

class Requirement(BaseModel):
    id: int = Field(description="A unique incremental integer ID")
    description: str = Field(description="The atomic business requirement extracted from the text")
    category: str = Field(description="e.g., Security, Logic, UI, Database, Performance")

class RequirementList(BaseModel):
    requirements: List[Requirement]

class VerificationResult(BaseModel):
    requirement_id: int
    status: str = Field(description="Must be exactly: MET, NOT_MET, or PARTIAL")
    justification: str
    evidence_files: List[str] = Field(description="Files that prove it was met (or where it's missing)")

# --- TUI Result Dataclasses ---

@dataclass
class FindingDetail:
    file_path: str
    line_start: int
    line_end: int
    severity: str
    agent: str
    title: str
    description: str
    remediation: str
    confidence: float = 1.0
    is_consolidated: bool = False
    consolidated_agents: list[str] = field(default_factory=list)

@dataclass
class BRDRequirement:
    req_id: str
    description: str
    status: str
    evidence_file: Optional[str] = None
    evidence_line: Optional[int] = None
    notes: str = ""

@dataclass
class ScanResult:
    session_id: str
    scanned_path: str
    duration_seconds: float
    files_analyzed: int
    findings: list[Finding]
    brd_requirements: list[BRDRequirement] = field(default_factory=list)
    exit_code: int = 0
    status: str = "complete"
    failed_agents: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

class TriageFile(BaseModel):
    file_path: str
    risk_level: str = Field(description="Must be HIGH or LOW")
    reason: str = Field(description="Brief reason for the risk level")

class TriageResult(BaseModel):
    scanned_path: str
    files: List[TriageFile]
    duration_seconds: float
    total_files: int

class SummaryOutput(BaseModel):
    purpose: str = Field(
        description="1-2 sentence description of the file's main responsibility"
    )
    key_functions: List[str] = Field(
        description="List of core function/class names and what they do."
    )


@dataclass
class VerifyResult:
    brd_file: str
    requirements: list[BRDRequirement]
    session_id: Optional[str] = None

@dataclass
class ReportResult:
    session_id: str
    markdown_path: str
    json_path: str
    scan_result: ScanResult

@dataclass
class ReviewConfig:
    style: str = "balanced"
    # "strict" | "balanced" | "lenient"
    
    focus_areas: list[str] = field(default_factory=list)
    # [] means no filtering — all areas included
    # options: "security","performance","bugs","style",
    #          "testing","documentation"
    custom_instructions: str = ""
    
    max_review_minutes: int = 10
    scan_depth: int = 2
    # 0: Triage (no agent review)
    # 1: Wave 1 (Architect + Developer only)
    # 2: Wave 1 + Wave 2 (Full review)


    def get_style_instruction(self) -> str:
        """Returns the style instruction string for agent prompts."""
        return {
            "strict":   "Be exhaustive. Flag all issues including minor ones.",
            "balanced": "Focus on important issues. Skip trivial style nitpicks.",
            "lenient":  "Flag only critical bugs and security risks. Ignore minor issues."
        }.get(self.style, "Focus on important issues.")

    def get_min_severity_for_style(self) -> list[str]:
        """Returns severities to KEEP based on style."""
        return {
            "strict":   ["CRITICAL", "HIGH", "MEDIUM", "LOW"],
            "balanced": ["CRITICAL", "HIGH", "MEDIUM"],
            "lenient":  ["CRITICAL", "HIGH"],
        }.get(self.style, ["CRITICAL", "HIGH", "MEDIUM"])

    def matches_focus(self, category: str) -> bool:
        """Returns True if finding category is in focus_areas.
        Always returns True if focus_areas is empty."""
        if not self.focus_areas:
            return True
        category_lower = category.lower()
        return any(f.lower() in category_lower 
                   for f in self.focus_areas)