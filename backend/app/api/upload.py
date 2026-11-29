from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.app.schemas import UploadResponse, UploadedFile, UploadError
from backend.app.services import ingestion,vector_store
from backend.app import config
from pathlib import Path
import shutil

router = APIRouter()

#  multiple file upload, check the file content for few alphabets if it actully mentioned format doc

# saving to upload_dir
upload_dir = config.settings.upload_dir
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"} #".csv"
# for pdf and docx
MAGIC_BYTES = {
    ".pdf": b"%PDF-",
    ".docx": b"PK\x03\x04",
}
# for txt and .md
TEXT_EXTENSIONS = {".txt", ".md"}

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

    elif ext in TEXT_EXTENSIONS:
        # Reading a sample (first 4 KB) to verify it's valid UTF-8 text and not a renamed binary file
        sample = file.file.read(4096)
        file.file.seek(0)

        if b"\x00" in sample:
            raise ValueError(f"Binary content detected in {ext} file.")

        try:
            sample.decode("utf-8")
        except UnicodeDecodeError:
            raise ValueError(f"Invalid UTF-8 text encoding in {ext} file.")
        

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

            uploaded.append(UploadedFile(
            filename=saved_path.name,
            chunk_count=summary["chunks_added"],
            skipped=summary["skipped"],
        ))


        except Exception as e:
            errors.append(UploadError(
                filename= str(file.filename) or"<unknown>",
                error= str(e)
            ))


    result = {"message":"file has been added successfully", 
            "uploaded_count": len(uploaded),
            "failed_count": len(errors),
            "uploaded": uploaded,
            "errors": errors}
    
    return UploadResponse(**result)


    

    
