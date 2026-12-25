from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from analyzer import analyze_cv_against_offer, extract_text_from_pdf

app = FastAPI(title="PerfilLaboralIA AI Service")


class AnalyzeRequest(BaseModel):
    cv_text: str
    offer_text: str


@app.get("/health")
def health():
    return {"status": "ok"}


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

    return analyze_cv_against_offer(payload.cv_text, payload.offer_text)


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
    return {"extracted_text": cv_text, **result}
