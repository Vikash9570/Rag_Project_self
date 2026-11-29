from backend.app.services.ingestion import ingest
from backend.app.services.vector_store import get_store
# from test_loader import test_doc_loader
from pathlib import Path

UPLOAD_FILE = Path(__file__).resolve().parents[1] / "backend" / "data" / "uploads" / "AbstractSIH.docx"

def test_ingest():
    print('starting test ingest')

    result = ingest(str(UPLOAD_FILE),get_store())
    print(result)



if __name__=="__main__":
    print('calling main function of test ingestion')
    test_ingest()