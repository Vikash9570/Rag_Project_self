import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.api import upload as upload_module


class FakeStore:
    def __init__(self):
        self.docs = {}
    def has_document(self, doc_id):
        return doc_id in self.docs
    def add(self, texts, metadatas, ids):
        self.docs[metadatas[0]["doc_id"]] = len(texts)


@pytest.fixture
def client(tmp_path, monkeypatch):
    store = FakeStore()
    monkeypatch.setattr(upload_module, "upload_dir", tmp_path)               # no writes to real uploads/
    monkeypatch.setattr(upload_module.vector_store, "get_store", lambda: store)
    return TestClient(app)


def post(client, *files):
    return client.post("/upload", files=[("files", f) for f in files])

TEXT = b"hello world. " * 100


def test_single_txt(client):
    body = post(client, ("notes.txt", TEXT, "text/plain")).json()
    assert body["uploaded_count"] == 1 and body["failed_count"] == 0


def test_multiple_files(client):
    body = post(client,
                ("a.txt", TEXT, "text/plain"),
                ("b.md", b"# Title\n" + TEXT, "text/markdown")).json()
    assert body["uploaded_count"] == 2


def test_partial_success(client):
    body = post(client,
                ("ok.txt", TEXT, "text/plain"),
                ("virus.exe", b"MZ....", "application/octet-stream")).json()
    assert body["uploaded_count"] == 1
    assert body["failed_count"] == 1
    assert body["errors"][0]["filename"] == "virus.exe"


def test_fake_pdf_rejected_by_magic_bytes(client):
    body = post(client, ("fake.pdf", b"this is not a pdf", "application/pdf")).json()
    assert body["failed_count"] == 1


def test_empty_file_fails(client):
    body = post(client, ("empty.txt", b"", "text/plain")).json()
    assert body["failed_count"] == 1


def test_path_traversal_stays_inside_upload_dir(client, tmp_path):
    post(client, ("../../evil.txt", TEXT, "text/plain"))
    saved = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert all(p.parent == tmp_path for p in saved)
    assert not (tmp_path.parent / "evil.txt").exists()


def test_no_files_is_422(client):
    assert client.post("/upload").status_code == 422


def test_duplicate_is_not_reindexed(client):
    f = ("dup.txt", TEXT, "text/plain")
    post(client, f)
    body = post(client, f).json()
    assert body["uploaded"][0]["chunk_count"] == 0     # after the schema fix: assert skipped is True


def test_response_contract(client):
    body = post(client, ("a.txt", TEXT, "text/plain")).json()
    assert {"message", "uploaded_count", "failed_count", "uploaded", "errors"} <= set(body)