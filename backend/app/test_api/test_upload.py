from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app.schemas import UploadResponse
from backend.app.services import ingestion,vector_store
from tests.test_loader import test_doc_loader
from backend.app import config
from pathlib import Path
import shutil

router = APIRouter()


@router.post("/test_upload", response_model=UploadResponse)
def upload_endpoint(file: UploadFile = File(...)) -> UploadResponse:
    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv"}
    # validating file format
    if not file.filename or Path(file.filename).suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise HTTPException(status_code=400, detail=f"Upload file is not in {SUPPORTED_EXTENSIONS}")

    # saving to upload_dir
    upload_dir = config.settings.upload_dir
    
    safe_name = Path(file.filename).name
    upload_dir.mkdir(parents=True,exist_ok=True)
    destination = upload_dir/safe_name

    try:
       with destination.open("wb") as buffer:
           shutil.copyfileobj(file.file,buffer)
    finally:
        file.file.close()

    summary = ingestion.ingest(str(destination), vector_store.get_store())

    if not summary:
        raise HTTPException(status_code=501, detail="Upload pipeline not implemented yet")
    
    return UploadResponse(message="file has been added successfully", chunks= summary['chunks_added'])


    

    
