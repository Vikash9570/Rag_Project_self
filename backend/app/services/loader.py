"""Read PDF / TXT / MD / DOCX files into raw text plus page metadata."""
import hashlib

import os
import tempfile
import shutil
from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, CSVLoader, TextLoader
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.exception import *
# import vector_store

# importing file from local dir

def load_document(local_path:str,source:str)->dict:
    # given path to load document 
    SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"} #".csv"

    ext = Path(local_path).suffix.lower()
    try:
        # for pdf
        if ext == ".pdf":
            loader = PyPDFLoader(local_path)

        # for txt
        elif ext == ".docx":
            loader = Docx2txtLoader(local_path)

        # for txt
        elif ext == {".txt", ".md"}:
            loader = TextLoader(local_path, encoding = "utf-8")
        
        # elif ext == ".csv":
        #     loader = CSVLoader(local_path, encoding = "utf-8")

        else:
            raise ValueError(f"unsupported file format: '{ext}' Allowed: {SUPPORTED_EXTENSIONS}")

        # general loader 
        pages = loader.load()
        # print(f"from root function pages {pages[0]}")
        if not pages or not any(d.page_content.strip() for d in pages):
            raise ValueError(f" No extractable text found in file: {Path(local_path).name}")

    except Exception as e:
        raise IngestionError(f'error occured at loader.py while loading the pdf: {e}')

    # adding metadata
    #  'page' key only for pdf format document for other format it throw key error
    for idx, page in enumerate(pages, start=1):
        page.metadata["source"] = source
    
    # If loader provided a 0-based 'page' (like PyPDFLoader), make it 1-based;
    # otherwise fallback to the 1-based enumerate index
    if "page" in page.metadata and isinstance(page.metadata["page"], int):
        page.metadata["page"] += 1
    else:
        page.metadata["page"] = idx

    # returning pages
    return pages
   


if __name__ == "__main__":
    pdf_path = Path(__file__).resolve().parents[3] / "backend" / "data" / "uploads" / "Abstract.pdf"
    print(load_document(str(pdf_path)))





