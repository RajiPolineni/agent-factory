from pydantic import BaseModel
from typing import List

class AgentCreate(BaseModel):
    agent_name: str
    agent_description: str
    sample_input: str

class AgentResponse(BaseModel):
    status: str
    agent_id: str
    path: str
    files_created: List[str]
    agent_name: str
    agent_slug: str
    install_status: str
    readme_content: str
