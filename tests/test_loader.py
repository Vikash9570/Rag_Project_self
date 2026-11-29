from pathlib import Path
from backend.app.services.loader import load_document  # Adjusted to function name

UPLOAD_DIR = Path("backend/data/uploads")
# pdf_files = UPLOAD_DIR.glob("*.pdf")
# print(pdf_files)
def test_doc_loader():
    _SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"} #".csv"
    
    # extracting formats of uploaded doc 
    formats = {
    f.suffix.lower()
    for f in UPLOAD_DIR.iterdir()
    if f.is_file() and f.suffix
    }
    # print(f"Total pages/documents: {pdf_files}")

    for format in formats:
        if format not in _SUPPORTED_EXTENSIONS:
            raise ValueError (f"file format is not as in supported ext {_SUPPORTED_EXTENSIONS}" )
        return

    for file in list[UPLOAD_DIR.iterdir()]:
        print(f"\nTesting: {file.name}")

        documents = load_document(str(file),'vikash')

        print(f"Total pages/documents: {len(documents)}")
        for doc in documents:
            print(f"Total pages/documents: {doc.metadata})")

            # for doc in documents:
            #     print("Metadata:", doc.metadata)
            #     print("Extracted content:")
            #     print(doc.page_content[:500])

            # assert len(documents) > 0
            # assert documents[0].page_content.strip() != ""

    print("\nPDF loader test completed successfully!")

if __name__ == "__main__":
    test_doc_loader()