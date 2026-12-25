import os
from pathlib import Path

from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from fpdf import FPDF
from pydantic import BaseModel

from analyzer import analyze_cv_against_offer, extract_text_from_pdf
from local_llm import (
    check_local_llm_status,
    generate_ai_recommendations,
    generate_career_document,
    get_openrouter_usage,
)


def _load_env_file() -> None:
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

app = FastAPI(title="PerfilLaboralIA AI Service")


class AnalyzeRequest(BaseModel):
    cv_text: str
    offer_text: str
    use_ai: bool = True


class GenerateDocumentRequest(BaseModel):
    doc_type: Literal["summary", "cover_letter", "interview_prep"]
    cv_text: str
    offer_text: str
    offer_title: str = ""
    company: str = ""
    detected_skills: list[str] = []
    missing_skills: list[str] = []


class ExportPdfRequest(BaseModel):
    title: str
    subtitle: str = ""
    content: str
    filename: str = "documento.pdf"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/llm-status")
def llm_status():
    return check_local_llm_status()


@app.get("/llm-usage")
def llm_usage():
    return get_openrouter_usage()


@app.post("/extract-text")
async def extract_text(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se admiten archivos PDF.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="El archivo PDF esta vacio.")

    try:
        text = extract_text_from_pdf(pdf_bytes)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"No se pudo leer el PDF: {exc}") from exc

    return {"text": text, "characters": len(text)}


@app.post("/analyze")
def analyze(payload: AnalyzeRequest):
    if not payload.offer_text.strip():
        raise HTTPException(status_code=422, detail="El texto de la oferta es obligatorio.")

    result = analyze_cv_against_offer(payload.cv_text, payload.offer_text)

    if payload.use_ai:
        ai_tips, source = generate_ai_recommendations(
            cv_text=payload.cv_text,
            offer_text=payload.offer_text,
            match_percentage=result["match_percentage"],
            detected_skills=result["detected_skills"],
            missing_skills=result["missing_skills"],
        )
        if ai_tips and source:
            result["recommendations"] = ai_tips
            result["recommendation_source"] = source
        else:
            result["recommendation_source"] = "rules"
    else:
        result["recommendation_source"] = "rules"

    return result


@app.post("/analyze-pdf")
async def analyze_pdf(
    file: UploadFile = File(...),
    offer_text: str = Form(...),
):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Solo se admiten archivos PDF.")

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(status_code=400, detail="El archivo PDF esta vacio.")

    try:
        cv_text = extract_text_from_pdf(pdf_bytes)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"No se pudo leer el PDF: {exc}") from exc

    result = analyze_cv_against_offer(cv_text, offer_text)
    result["recommendation_source"] = "rules"
    return {"extracted_text": cv_text, **result}


@app.post("/generate-document")
def generate_document(payload: GenerateDocumentRequest):
    if not payload.offer_text.strip():
        raise HTTPException(status_code=422, detail="El texto de la oferta es obligatorio.")

    content, source = generate_career_document(
        doc_type=payload.doc_type,
        cv_text=payload.cv_text,
        offer_text=payload.offer_text,
        offer_title=payload.offer_title,
        company=payload.company,
        detected_skills=payload.detected_skills,
        missing_skills=payload.missing_skills,
    )
    return {"type": payload.doc_type, "content": content, "source": source}


def _safe_pdf_text(text: str) -> str:
    return text.encode("latin-1", "replace").decode("latin-1")


@app.post("/export-pdf")
def export_pdf(payload: ExportPdfRequest):
    if not payload.content.strip():
        raise HTTPException(status_code=422, detail="El contenido del documento esta vacio.")

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 9, _safe_pdf_text(payload.title))

    if payload.subtitle.strip():
        pdf.ln(1)
        pdf.set_font("Helvetica", "I", 11)
        pdf.multi_cell(0, 7, _safe_pdf_text(payload.subtitle))

    pdf.ln(4)
    pdf.set_font("Helvetica", size=11)
    for paragraph in payload.content.splitlines():
        if paragraph.strip():
            pdf.multi_cell(0, 6.5, _safe_pdf_text(paragraph))
        else:
            pdf.ln(3)

    safe_name = payload.filename if payload.filename.lower().endswith(".pdf") else f"{payload.filename}.pdf"
    pdf_bytes = bytes(pdf.output())

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
