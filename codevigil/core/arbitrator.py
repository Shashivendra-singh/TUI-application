import logging
from collections import defaultdict
import math
import re
from codevigil.core.schemas import Finding, ReviewConfig

logger = logging.getLogger(__name__)

def get_cosine_similarity(str1: str, str2: str) -> float:
    def get_words(text):
        return re.findall(r'\w+', text.lower())
    
    vec1 = get_words(str1)
    vec2 = get_words(str2)
    
    intersection = set(vec1) & set(vec2)
    numerator = sum([vec1.count(x) * vec2.count(x) for x in intersection])
    
    sum1 = sum([vec1.count(x)**2 for x in set(vec1)])
    sum2 = sum([vec2.count(x)**2 for x in set(vec2)])
    denominator = math.sqrt(sum1) * math.sqrt(sum2)
    
    if not denominator:
        return 0.0
    else:
        return float(numerator) / denominator

class LeadArbitrator:
    def arbitrate(self, findings: list[Finding], review_config: ReviewConfig = None) -> list[Finding]:
        # Step 1: Deduplicate
        grouped = defaultdict(list)
        for f in findings:
            grouped[(str(f.file_path), f.line_start, f.line_end)].append(f)
            
        consolidated_findings = []
        severity_rank = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}
        
        for loc, duplicates in grouped.items():
            if not duplicates:
                continue
                
            # If 1 finding, just keep it
            if len(duplicates) == 1:
                consolidated_findings.append(duplicates[0])
                continue
                
            # 2+ findings share exactly the same location
            duplicates.sort(key=lambda x: severity_rank.get(x.severity.upper(), 0), reverse=True)
            base_finding = duplicates[0]
            
            # Keep one finding, set is_consolidated
            base_finding.is_consolidated = True
            base_finding.consolidated_agents = list({d.agent for d in duplicates})
            
            # Step 2: Conflict Detection (on remediation strings)
            contested = False
            viewpoints = []
            
            for i in range(len(duplicates)):
                for j in range(i + 1, len(duplicates)):
                    sim = get_cosine_similarity(duplicates[i].remediation, duplicates[j].remediation)
                    if sim < 0.3:
                        contested = True
                viewpoints.append({"agent": duplicates[i].agent, "remediation": duplicates[i].remediation})
            
            if contested:
                setattr(base_finding, "contested", True)
                setattr(base_finding, "contested_viewpoints", viewpoints)
                base_finding.remediation = "Contested — see viewpoints. Human review required."
            else:
                setattr(base_finding, "contested", False)
                # Merge descriptions: keep longest, append others
                longest_desc_finding = max(duplicates, key=lambda x: len(x.description))
                merged_desc = longest_desc_finding.description
                for d in duplicates:
                    if d != longest_desc_finding:
                        merged_desc += f"\n- {d.description}"
                base_finding.description = merged_desc

            consolidated_findings.append(base_finding)
            
        # Step 3: Sort output
        # 1. severity (CRITICAL > HIGH > MEDIUM > LOW > INFO)
        # 2. contested findings first within each severity band
        consolidated_findings.sort(key=lambda f: (
            severity_rank.get(f.severity.upper(), 0),
            1 if getattr(f, "contested", False) else 0
        ), reverse=True)
        
        # Step 4 — Apply ReviewConfig filters (only if config provided)
        if review_config is not None:
            # Filter by severity based on style
            allowed_severities = review_config.get_min_severity_for_style()
            consolidated_findings = [f for f in consolidated_findings 
                        if getattr(f, "severity", "LOW").upper() in allowed_severities]
            
            # Filter by focus area
            if review_config.focus_areas:
                consolidated_findings = [f for f in consolidated_findings 
                            if review_config.matches_focus(f.title)]

        return consolidated_findings
