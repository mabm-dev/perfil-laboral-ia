from io import BytesIO
from fastapi.testclient import TestClient
from fpdf import FPDF

from main import app

client = TestClient(app)


def _make_pdf_bytes(text: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 10, text)
    output = pdf.output()
    return bytes(output)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_llm_status_returns_structure():
    response = client.get("/llm-status")
    assert response.status_code == 200
    data = response.json()
    assert "available" in data
    assert isinstance(data["models"], list)


def test_llm_usage_returns_expected_fields(monkeypatch):
    import local_llm

    local_llm._USAGE_CACHE["at"] = None
    local_llm._USAGE_CACHE["data"] = None

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "data": {
                    "usage": 0.0123,
                    "usage_daily": 0.0012,
                    "limit": 5.0,
                    "limit_remaining": 4.9877,
                }
            }

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setattr(local_llm.httpx, "get", lambda *args, **kwargs: FakeResponse())

    response = client.get("/llm-usage")
    assert response.status_code == 200
    data = response.json()
    assert data["available"] is True
    assert data["usage_total"] == 0.0123
    assert data["usage_daily"] == 0.0012
    assert data["limit_remaining"] == 4.9877


def test_analyze_detects_matching_and_missing_skills():
    payload = {
        "cv_text": "Desarrollador web con experiencia en PHP, Laravel, React, PostgreSQL y Git.",
        "offer_text": "Buscamos persona con PHP, Laravel, React, Docker, Redis y PostgreSQL.",
    }
    response = client.post("/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["match_percentage"] == 67
    assert set(data["detected_skills"]) == {"PHP", "Laravel", "React", "PostgreSQL"}
    assert set(data["missing_skills"]) == {"Docker", "Redis"}
    assert data["recommendation_source"] in {"rules", "local_llm", "openrouter"}
    assert len(data["recommendations"]) >= 1


def test_openrouter_payload_uses_toreto_pattern(monkeypatch):
    import local_llm

    captured = {}

    class FakeResponse:
        status_code = 200

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": "Anade ejemplos concretos con Docker en tu seccion de proyectos.\nDestaca tus APIs REST creadas con Laravel y PHP."
                        }
                    }
                ]
            }

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return FakeResponse()

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.setenv("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash-1017")
    monkeypatch.setattr(local_llm.httpx, "post", fake_post)

    response = client.post(
        "/analyze",
        json={
            "cv_text": "Experiencia en PHP y Laravel.",
            "offer_text": "Buscamos PHP, Laravel y Docker.",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["recommendation_source"] == "openrouter"
    assert captured["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer test-key"
    assert captured["json"]["reasoning"] == {"effort": "none"}
    assert captured["json"]["provider"] == {"sort": "price"}
    assert captured["json"]["model"] == "deepseek/deepseek-v4.1-flash-1017"
    assert len(data["recommendations"]) == 2


def test_extract_text_from_pdf():
    pdf_bytes = _make_pdf_bytes("CV de prueba con Python, FastAPI y SQL.")
    response = client.post(
        "/extract-text",
        files={"file": ("cv.pdf", BytesIO(pdf_bytes), "application/pdf")},
    )
    assert response.status_code == 200
    data = response.json()
    assert "Python" in data["text"]
    assert "FastAPI" in data["text"]
    assert data["characters"] > 0


def test_analyze_pdf_end_to_end():
    pdf_bytes = _make_pdf_bytes("Experiencia en Python, FastAPI, Docker y GitHub.")
    response = client.post(
        "/analyze-pdf",
        files={"file": ("cv.pdf", BytesIO(pdf_bytes), "application/pdf")},
        data={"offer_text": "Se requiere Python, FastAPI, Docker y Kubernetes."},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["match_percentage"] == 75
    assert "Kubernetes" in data["missing_skills"]
    assert "Python" in data["detected_skills"]


def test_generate_document_fallback_without_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    response = client.post(
        "/generate-document",
        json={
            "doc_type": "cover_letter",
            "cv_text": "Experiencia en PHP y Laravel.",
            "offer_text": "Buscamos PHP y Laravel.",
            "offer_title": "Backend PHP",
            "company": "Acme",
            "detected_skills": ["PHP", "Laravel"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["type"] == "cover_letter"
    assert data["source"] == "template"
    assert "Backend PHP" in data["content"]
    assert "Acme" in data["content"]


def test_generate_interview_prep_fallback_without_key(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    response = client.post(
        "/generate-document",
        json={
            "doc_type": "interview_prep",
            "cv_text": "Experiencia en PHP y Laravel.",
            "offer_text": "Buscamos PHP, Laravel y Docker.",
            "offer_title": "Backend PHP",
            "company": "Acme",
            "detected_skills": ["PHP", "Laravel"],
            "missing_skills": ["Docker"],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["type"] == "interview_prep"
    assert data["source"] == "template"
    assert "Docker" in data["content"]


def test_export_pdf_returns_valid_pdf():
    response = client.post(
        "/export-pdf",
        json={
            "title": "Carta de presentación",
            "subtitle": "Backend Laravel — Acme",
            "content": "Hola,\n\nAporto experiencia en PHP, Laravel y React.\n\nUn saludo.",
            "filename": "carta-backend.pdf",
        },
    )
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")
