from fastapi import APIRouter, HTTPException
from app.schemas.agent import AgentCreate, AgentResponse
from app.services.agent_factory import agent_factory

router = APIRouter(prefix="/api/agents", tags=["agents"])

@router.post("/create", response_model=AgentResponse)
async def create_agent(agent_data: AgentCreate):
    """
    Endpoint to trigger the Agent Factory scaffold generation.
    It calls the service layer to perform file operations.
    """
    try:
        # Delegate logic to the service layer for thin router principle
        result = agent_factory.create_agent(agent_data)
        return result
    except Exception as e:
        # Log error in real-world scenario
        raise HTTPException(status_code=500, detail=str(e))
