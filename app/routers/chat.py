from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import llm
from ..database import get_db
from ..deps import get_current_user, require_admin
from ..models import User
from ..rag import answer_question, reindex_knowledge
from ..schemas import ChatRequest, ChatResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    return answer_question(db, user.id, body.question)


@router.post("/reindex")
def reindex(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    try:
        return {"chunks_indexed": reindex_knowledge(db)}
    except llm.LLMError as exc:
        raise HTTPException(status_code=503, detail=str(exc))