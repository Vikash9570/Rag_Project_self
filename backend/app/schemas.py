from pydantic import BaseModel, Field



class UploadedFile(BaseModel):
    filename: str
    chunk_count: int
    skipped: bool = False


class UploadError(BaseModel):
    filename: str
    error: str


class UploadResponse(BaseModel):
    message: str
    uploaded_count: int
    failed_count: int
    uploaded: list[UploadedFile]
    errors: list[UploadError]

class AskRequest(BaseModel):
    question: str = Field(min_length=1)


class Source(BaseModel):
    text: str
    source: str
    page: int | None = None


class AskResponse(BaseModel):
    answer: str
    
class Evaluation(BaseModel):
    text: str
    metadata: dict
    distance: float | None = None
    rrf_score: float | None = None
    source: str