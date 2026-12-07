from unittest.mock import patch

import chromadb
from fastapi.testclient import TestClient

from app.main import app
from app.services import gemini_service, ollama_service


client = TestClient(app)


def test_root():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "MFC AI Service is running"
    }


def test_swagger():
    response = client.get("/docs")

    assert response.status_code == 200


def test_temporary_routes_removed():
    assert client.post("/test-gemini").status_code == 404
    assert client.post("/test-ollama").status_code == 404


def test_gemini_service(monkeypatch):
    monkeypatch.setattr(
        gemini_service, "GEMINI_API_KEY", "dummy-key"
    )
    monkeypatch.setattr(
        gemini_service, "GEMINI_MODEL", "dummy-model"
    )

    with patch.object(gemini_service.genai, "Client") as mock_client:
        instance = mock_client.return_value.__enter__.return_value
        instance.models.generate_content.return_value.text = (
            "Jawaban Gemini berhasil"
        )

        result = gemini_service.generate_response("Pertanyaan dummy")

        assert result == "Jawaban Gemini berhasil"


def test_ollama_service(monkeypatch):
    monkeypatch.setattr(
        ollama_service, "OLLAMA_URL", "http://localhost:11434"
    )
    monkeypatch.setattr(
        ollama_service, "OLLAMA_MODEL", "qwen3:4b-instruct"
    )

    with patch.object(ollama_service.httpx, "Client") as mock_client:
        instance = mock_client.return_value.__enter__.return_value
        instance.post.return_value.json.return_value = {
            "response": "Jawaban Ollama berhasil"
        }

        result = ollama_service.generate_response("Pertanyaan dummy")

        assert result == "Jawaban Ollama berhasil"


def test_chromadb(tmp_path):
    chroma_client = chromadb.PersistentClient(
        path=str(tmp_path / "chroma_test")
    )

    collection = chroma_client.get_or_create_collection(
        name="test_collection",
        embedding_function=None,
    )

    collection.add(
        ids=["doc_001", "doc_002"],
        documents=["Penyimpanan ayam", "Pencatatan stok"],
        embeddings=[[1.0, 0.0], [0.0, 1.0]],
    )

    assert collection.count() == 2

    results = collection.query(
        query_embeddings=[[1.0, 0.0]],
        n_results=1,
    )

    assert results["ids"][0][0] == "doc_001"