import os
import uuid
import json
import logging
import subprocess
from typing import Dict, List
import google.generativeai as genai
from app.schemas.agent import AgentCreate

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgentFactoryService:
    def __init__(self, base_path: str = "generated_agents"):
        # The base path where all agents will be stored
        self.base_path = os.path.abspath(os.path.join(os.getcwd(), base_path))
        os.makedirs(self.base_path, exist_ok=True)
        
        # Initialize Gemini if API key is in environment
        self.api_key = os.environ.get("GOOGLE_API_KEY")
        if self.api_key:
            genai.configure(api_key=self.api_key)
            # Enabling strict JSON mode to ensure valid structure
            self.model = genai.GenerativeModel(
                model_name='gemini-2.5-flash-preview-09-2025',
                generation_config={
                    "temperature": 0.1,
                    "max_output_tokens": 8192,  # Current safe limit for Flash Preview models
                    "response_mime_type": "application/json",
                }
            )
        else:
            logger.warning("GOOGLE_API_KEY not found in environment. Agent generation will fall back to mock.")
            self.model = None

    def create_agent(self, agent_data: AgentCreate) -> Dict:
        """
        Generates a new agent project based on user intent with deterministic policy enforcement.
        Extends creation by automatically installing the agent as an editable package.
        """
        agent_id = f"agent_{uuid.uuid4().hex[:8]}"
        agent_dir = os.path.join(self.base_path, agent_id)
        # Ensure slug uses underscores for package name compatibility
        agent_slug = agent_data.agent_name.lower().replace(" ", "_").replace("-", "_")
        pkg_dir = os.path.join(agent_dir, agent_slug)
        
        logger.info(f"Generating hardened agent '{agent_data.agent_name}' in {agent_dir}")

        # 1. Deterministic Intent Extraction (Rule-Based)
        intent = self._extract_intent(agent_data.agent_name, agent_data.agent_description)

        # 2. Generate code via LLM with injected intent
        generated_files = self._generate_hardened_code(agent_data, intent)

        # 3. Create directories
        os.makedirs(agent_dir, exist_ok=True)
        os.makedirs(pkg_dir, exist_ok=True)
        os.makedirs(os.path.join(pkg_dir, "tests"), exist_ok=True)

        # 4. Write files to the directory
        created_files = []
        root_files = ["pyproject.toml", "requirements.txt", "README.md"]
        
        for filename, content in generated_files.items():
            # Handle cases where LLM might prefix keys with the package name (e.g. "ai_reader/agent.py")
            clean_filename = filename
            if filename.startswith(f"{agent_slug}/"):
                clean_filename = filename[len(agent_slug)+1:]
            
            if clean_filename in root_files:
                file_path = os.path.join(agent_dir, clean_filename)
            else:
                # Move everything else into the package directory
                file_path = os.path.join(pkg_dir, clean_filename)
            
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content)
            created_files.append(clean_filename)

        # 5. Automatically install the agent in the current environment
        try:
            logger.info(f"Installing agent '{agent_slug}' in editable mode...")
            # Use --no-deps to speed up and avoid conflicts during reload
            subprocess.run(
                ["pip", "install", "--no-deps", "-e", "."], 
                cwd=agent_dir, 
                check=True, 
                capture_output=True, 
                text=True,
                timeout=30 # Add timeout to prevent hanging
            )
            logger.info(f"Successfully installed '{agent_slug}'.")
            install_status = "success"
        except subprocess.TimeoutExpired:
            logger.error("Pip install timed out.")
            install_status = "failed: timeout"
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to install agent: {e.stderr}")
            install_status = f"failed: {e.stderr}"

        # 6. Return success data
        return {
            "status": "success",
            "agent_id": agent_id,
            "agent_name": agent_data.agent_name,
            "agent_slug": agent_slug,
            "path": f"generated_agents/{agent_id}",
            "files_created": created_files,
            "install_status": install_status,
            "readme_content": generated_files.get("README.md", "README not generated.")
        }

    def _extract_intent(self, agent_name: str, description: str) -> Dict:
        """
        Extracts intent deterministically from user text using rule-based logic.
        Considers both name and description.
        """
        combined_text = (agent_name + " " + description).lower()
        
        # LLM Access check
        llm_keywords = ["llm", "ai", "model", "gpt", "gemini", "intelligent", "generate", "chat"]
        llm_access = any(k in combined_text for k in llm_keywords)
        
        # Document Access check
        doc_keywords = ["document", "pdf", "file", "extract", "reading", "parse", "reader", "doc"]
        doc_access = any(k in combined_text for k in doc_keywords)
        
        # Role inference (Basic)
        admin_only = "admin" in combined_text
        
        # Action-based roles
        roles = {
            "admin": ["execute", "view"],
            "user": ["execute", "view"]
        }
        
        if admin_only:
            roles["user"] = ["view"]
            
        return {
            "llm_access": llm_access,
            "document_access": doc_access,
            "roles": roles,
            "admin_only": admin_only
        }

    def _generate_hardened_code(self, agent_data: AgentCreate, intent: Dict) -> Dict[str, str]:
        """
        Calls Gemini to generate hardened code structure following strict policy rules.
        """
        if not self.model:
            return self._mock_hardened_generator(agent_data, intent)

        agent_slug = agent_data.agent_name.lower().replace(" ", "_").replace("-", "_")
        prompt = f"""
        You are a Principal Agentic AI Platform Engineer. Generate the "Perfect Agent" Python package.
        
        REFERENCE: input_output_agent pattern.
        
        USER INPUT:
        - Name: {agent_data.agent_name}
        - Description: {agent_data.agent_description}
        - Slug: {agent_slug}

        DETERMINISTIC POLICIES:
        - llm_access: {intent['llm_access']}
        - document_access: {intent['document_access']}
        - roles/actions: {json.dumps(intent['roles'])}

        STRICT ARCHITECTURE RULES:
        1. Package Name: "{agent_slug}". All files must be at the root of the JSON (no "{agent_slug}/" prefix in keys).
        2. agent.py: MUST expose `class Agent`:
           - `__init__(self, role, token=None, llm_key=None, model="gemini-1.5-flash")`
           - `load(self, file_path)` -> Use `extract_document` from .utils.
           - `ask(self, query)` -> Use `call_llm` from .utils.
           - `run(self, text)` -> Convenience wrapper.
        3. utils.py: MUST implement:
           - `extract_document(path)`: Use `pypdf.PdfReader` for PDFs, open() for .txt.
           - `call_llm(prompt, api_key, model)`: Use `google.generativeai` SDK.
        4. Imports: Ensure `os`, `typing`, `google.generativeai as genai`, and `pypdf` are imported where needed.
        5. Build System: pyproject.toml MUST use `setuptools.build_meta`.
        6. Security: Call `authorize(role, "execute")` in every public method. Use `POLICY` from .policy.

        Return ONLY a JSON object with these keys: 
        "__init__.py", "agent.py", "auth.py", "authorize.py", "cli.py", "config.py", "errors.py", "policy.py", "utils.py", "tests/test_agent.py", "pyproject.toml", "requirements.txt", "README.md".
        """

        try:
            response = self.model.generate_content(prompt)
            # When using response_mime_type: "application/json", text is raw JSON
            return json.loads(response.text.strip())
        except Exception as e:
            logger.error(f"Gemini generation or parsing failed: {e}")
            return self._mock_hardened_generator(agent_data, intent)

    def _mock_hardened_generator(self, agent_data: AgentCreate, intent: Dict) -> Dict[str, str]:
        agent_slug = agent_data.agent_name.lower().replace(" ", "_").replace("-", "_")
        return {
            "__init__.py": f"from .agent import Agent\nfrom .agent import run\nVERSION = '0.1.0'\n",
            "agent.py": f"""
from .auth import authenticate
from .authorize import authorize
from .policy import POLICY, check_policy
from .errors import AuthenticationError, AuthorizationError, PolicyViolationError
from .utils import extract_document, call_llm

class Agent:
    def __init__(self, role, token=None, llm_key=None, model="gemini-1.5-flash"):
        self.role = role
        self.token = token
        self.llm_key = llm_key
        self.model = model
        self.context = None

    def load(self, file_path: str):
        authorize(self.role, "execute")
        if not POLICY["document_access"]:
            raise PolicyViolationError("Document access is disabled by policy.")
        self.context = extract_document(file_path)
        return True

    def ask(self, query: str):
        authorize(self.role, "execute")
        check_policy(query)
        if not POLICY["llm_access"]:
            raise PolicyViolationError("LLM access is disabled by policy.")
        
        prompt = f"Context: {{self.context}}\\n\\nQuery: {{query}}"
        return call_llm(prompt, self.llm_key, self.model)

def run(input_text: str, role: str = "user") -> dict:
    # Convenience function for compatibility
    try:
        agent = Agent(role=role)
        if POLICY["document_access"]:
            agent.load("mock_doc.txt")
        output = agent.ask(input_text)
        return {{
            "status": "success",
            "agent": "{agent_data.agent_name}",
            "output": output,
            "role": role
        }}
    except Exception as e:
        return {{"status": "error", "message": str(e)}}
""",
            "auth.py": "def authenticate(token: str = None): return True",
            "authorize.py": """
from .policy import POLICY
from .errors import AuthorizationError

def authorize(role: str, action: str):
    allowed_actions = POLICY["roles"].get(role, [])
    if action not in allowed_actions:
        raise AuthorizationError(f"Role '{role}' is not authorized to perform action '{action}'.")
    return True
""",
            "policy.py": f"""
POLICY = {{
    "llm_access": {intent['llm_access']},
    "document_access": {intent['document_access']},
    "roles": {json.dumps(intent['roles'])}
}}

def check_policy(input_text: str):
    if "restricted" in input_text.lower():
        from .errors import PolicyViolationError
        raise PolicyViolationError("Input violation.")
    return True
""",
            "utils.py": f"""
import os
from .policy import POLICY
from .errors import PolicyViolationError

def extract_document(path: str):
    if POLICY["document_access"] is False:
        raise PolicyViolationError("Document access is disabled by policy.")
    
    if not os.path.exists(path):
        return f"File not found: {{path}}"
    
    ext = os.path.splitext(path)[1].lower()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            reader = PdfReader(path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\\n"
            return text.strip()
        except ImportError:
            return "Error: pypdf not installed."
    elif ext == ".txt":
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    return f"Unsupported file type: {{ext}}"

def call_llm(prompt: str, api_key: str = None, model: str = None):
    if POLICY["llm_access"] is False:
        raise PolicyViolationError("LLM access is disabled by policy.")
    
    if not api_key:
        return "Error: No API key provided for LLM."

    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        m = genai.GenerativeModel(model or "gemini-1.5-flash")
        response = m.generate_content(prompt)
        return response.text.strip()
    except ImportError:
        return "Error: google-generativeai not installed."
    except Exception as e:
        return f"LLM Error: {{str(e)}}"
""",
            "config.py": f"NAME='{agent_data.agent_name}'",
            "errors.py": """
class AuthenticationError(Exception): pass
class AuthorizationError(Exception): pass
class PolicyViolationError(Exception): pass
""",
            "cli.py": "def main(): pass",
            "requirements.txt": "pytest\npypdf",
            "pyproject.toml": f'''
[build-system]
requires = ["setuptools>=61.0"]
build-backend = "setuptools.build_meta"

[project]
name = "{agent_slug}"
version = "0.1.0"
description = "Generated agent"
requires-python = ">=3.8"

[tool.setuptools]
packages = ["{agent_slug}"]
''',
            "README.md": f"""# {agent_data.agent_name}
## Usage
```python
from {agent_slug}.agent import Agent
agent = Agent(role="admin", llm_key="YOUR_KEY")
agent.load("document.pdf")
response = agent.ask("What is the summary?")
print(response)
```
""",
            "tests/test_agent.py": f"""
import pytest
from {agent_slug}.agent import Agent

def test_flow():
    agent = Agent(role="admin")
    if agent.load("test.txt"):
        res = agent.ask("hello")
        assert res is not None
"""
        }

# Singleton instance
agent_factory = AgentFactoryService()
