"""AI assistant endpoint: POST /api/assistant/ask."""

from fastapi import APIRouter, Depends

from app.core.logging import get_logger
from app.models import User
from app.schemas import AssistantAnswer, AssistantQuestion
from app.services.assistant_service import ask_assistant
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/assistant", tags=["assistant"])
logger = get_logger(__name__)


@router.post("/ask", response_model=AssistantAnswer)
def ask(payload: AssistantQuestion, user: User = Depends(get_current_user)) -> AssistantAnswer:
    """Answer a security question; optionally conditioned on a stored scan."""
    scan_context: str | None = None
    if payload.scan_id is not None:
        scan_context = (
            f"The user is asking about scan #{payload.scan_id}. Keep the answer conceptual; "
            "do not assert the site is secure or unsafe."
        )
    return ask_assistant(payload.question, scan_context)
