import yaml
from pathlib import Path
from typing import List, Optional
from rich.console import Console

console = Console()

class SkillsEngine:
    def __init__(self, skills_root: Optional[Path] = None):
        self.skills_root = skills_root or Path("skills").resolve()
        self.config_path = self.skills_root / "config.yaml"
        self.active_skills = self._load_config()

    def _load_config(self) -> List[str]:
        if not self.config_path.exists():
            return []
        try:
            with open(self.config_path, "r") as f:
                data = yaml.safe_load(f)
                return data.get("active_skills", [])
        except Exception as e:
            console.print(f"[yellow]Warning: Could not load skills config: {e}[/yellow]")
            return []

    def get_skills_prompt(self, agent_role: str = "agent") -> str:
        """
        Combines active skill definitions into a single prompt block.
        """
        if not self.active_skills:
            return ""

        prompt_parts = ["\n### ACTIVE DISCIPLINES & SKILLS"]
        for skill_name in self.active_skills:
            skill_path = self.skills_root / skill_name / "SKILL.md"
            if skill_path.exists():
                try:
                    content = skill_path.read_text(encoding="utf-8")
                    # Extract the core rules (skip frontmatter)
                    if "---" in content:
                        parts = content.split("---")
                        if len(parts) >= 3:
                            content = parts[2].strip()
                    prompt_parts.append(f"\n#### Skill: {skill_name}\n{content}")
                except Exception:
                    continue
        
        return "\n".join(prompt_parts)

# Global instance for shared access
_engine = None

def get_skills_engine(root: Optional[Path] = None) -> SkillsEngine:
    global _engine
    if _engine is None:
        _engine = SkillsEngine(root)
    return _engine
