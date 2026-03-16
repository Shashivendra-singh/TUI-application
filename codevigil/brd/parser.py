from pathlib import Path
from langchain_core.prompts import ChatPromptTemplate
from codevigil.core.session import SessionManager
from codevigil.providers.base import BaseProvider
from codevigil.core.schemas import RequirementList

class BRDParser:
    """
    Parses a Markdown Business Requirement Document (.md) and extracts 
    verifiable requirements into the SQLite database.
    """
    def __init__(self, session: SessionManager, provider: BaseProvider):
        self.session = session
        self.provider = provider

    def parse_and_store(self, brd_path: Path):
        print(f"📄 Reading BRD from: {brd_path}")
        if not brd_path.exists():
            raise FileNotFoundError(f"BRD file not found: {brd_path}")
            
        content = brd_path.read_text(errors='ignore')
        
        # 1. Ask the LLM to extract structured requirements
        prompt = ChatPromptTemplate.from_messages([
            ("system", "You are an expert Business Analyst. Extract all distinct, testable software requirements from the following document. Return them as a structured list."),
            ("user", "Document Context:\n\n{document}")
        ])
        
        print("🧠 Extracting requirements via LLM...")
        # Notice how clean this is compared to regex!
        result: RequirementList = self.provider.invoke_structured(
            prompt=prompt,
            output_schema=RequirementList,
            document=content
        )
        
        # 2. Save the extracted requirements to SQLite
        self._save_to_db(result)
        print(f"✅ Successfully extracted and saved {len(result.requirements)} requirements.")

    def _save_to_db(self, req_list: RequirementList):
        with self.session.get_connection() as conn:
            for req in req_list.requirements:
                conn.execute(
                    "INSERT INTO brd_requirements (requirement, status) VALUES (?, ?)",
                    (req.description, 'PENDING')
                )
            conn.commit()