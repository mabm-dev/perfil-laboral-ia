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
    assert data["recommendation_source"] in {"rules", "local_llm"}
    assert len(data["recommendations"]) >= 1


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
