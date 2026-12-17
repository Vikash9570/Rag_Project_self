from fastapi import APIRouter, HTTPException

from backend.app.schemas import AskRequest, AskResponse, Evaluation
from backend.app.services.vector_store import get_store
#  for evaluation purpose response
# from eval import run_eval

router = APIRouter()


@router.post("/test_evaluation", response_model = Evaluation)
def evaluation_endpoint(req: AskRequest) -> Evaluation:
    results = get_store().search(req.question)
    if not results:
        raise HTTPException(status_code=404, detail="No relevant documents found")
    return Evaluation(**results[0])


