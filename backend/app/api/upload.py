from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app.schemas import UploadResponse
from backend.app.services import ingestion,vector_store
from backend.app import config
from pathlib import Path
import shutil

router = APIRouter()

#  multiple file upload, check the file content for few alphabets if it actully mentioned format doc

# saving to upload_dir
upload_dir = config.settings.upload_dir
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"} #".csv"
MAGIC_BYTES = {
    ".pdf": b"%PDF-",
    ".docx": b"PK\x03\x04",
}

def _validate_and_save(file:UploadFile)->Path:
    if not file.filename:
        raise ValueError("Missing filename.")

    safe_name = Path(file.filename).name
    ext = Path(safe_name).suffix.lower()

    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"unsupported extension '{ext}'. allowed: {sorted(SUPPORTED_EXTENSIONS)}")

    # checking if file content is curropted or invalid content
    if ext in MAGIC_BYTES:
        expected = MAGIC_BYTES[ext]
        header = file.file.read(len(expected))
        file.file.seek(0)
        if header != expected:
            raise ValueError(f"Invalid or corrupted{ext} file content.")

    upload_dir.mkdir(parents=True,exist_ok=True)
    destination = upload_dir/safe_name

    try:
        with destination.open("wb") as buffer:
            shutil.copyfileobj(file.file,buffer)
    finally:
        file.file.close()

    return destination
     

@router.post("/upload", response_model=UploadResponse)
def upload_endpoint(files: list[UploadFile] = File(...)) -> UploadResponse:
    # validating if not pdf file
    if not files:
        raise HTTPException(status_code=400, detail="no file provided. ")

    uploaded = []
    errors = []

    for file in files:
        try:
            saved_path = _validate_and_save(file)
            summary = ingestion.ingest(str(saved_path), vector_store.get_store())

            uploaded.append({
                "filename": saved_path.name,
                "saved_to": str(saved_path),
                "chunk_count": summary.get("chunks_added",0)
            })

        except Exception as e:
            errors.append({
                "filename": file.filename or"<unknown>",
                "error": str(e)
            })


    result = {"message":"file has been added successfully", 
            "uploaded_count": len(uploaded),
            "failed_count": len(errors),
            "uploaded": uploaded,
            "errors": errors}
    
    return UploadResponse(**result)


    

    
