"""PlacementPilot API + web page.

Run locally:  uvicorn app:app --reload   then open http://127.0.0.1:8000
Nothing the user sends is stored on the server. The application tracker lives in the
user's own browser.
"""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from placementpilot import match, planner, prep, resume as rs, writer
from placementpilot.llm import LLM, LLMError

STATIC = Path(__file__).resolve().parent / "static"
MAX_PDF = 5 * 1024 * 1024

app = FastAPI(title="PlacementPilot", version="1.0.0")
llm = LLM()


class MatchIn(BaseModel):
    resume: str = Field(min_length=50, max_length=30000)
    jd: str = Field(min_length=50, max_length=20000)


class OutreachIn(MatchIn):
    company: str = Field(default="", max_length=120)
    recipient: str = Field(default="", max_length=200)


class ExtractIn(BaseModel):
    company: str = Field(min_length=1, max_length=120)
    text: str = Field(min_length=100, max_length=40000)


class Topic(BaseModel):
    topic: str = Field(min_length=1, max_length=200)
    weight: int = Field(default=3, ge=1, le=5)


class PlanIn(BaseModel):
    test_date: str
    hours_per_day: float = Field(gt=0, le=14)
    topics: list[Topic] = Field(min_length=1, max_length=20)
    today: str | None = None


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "ai": "ready" if llm.ready else "no API key (AI features off)"}


@app.post("/api/resume/pdf")
async def resume_pdf(file: UploadFile = File(...)):
    data = await file.read()
    if len(data) > MAX_PDF:
        raise HTTPException(413, "PDF is larger than 5 MB.")
    if not data.startswith(b"%PDF"):
        raise HTTPException(400, "That file is not a PDF.")
    try:
        text = rs.pdf_text(data)
    except Exception:
        raise HTTPException(400, "Could not read this PDF. Paste the resume text instead.")
    if len(text) < 50:
        raise HTTPException(400, "No text found in this PDF (is it a scanned image?). Paste the text instead.")
    return {"text": text, "skills": sorted(match.sk.extract(text))}


@app.post("/api/match")
def do_match(body: MatchIn):
    return match.fit(body.resume, body.jd)


def _ai(fn, *args):
    try:
        return fn(*args, llm)
    except LLMError as e:
        raise HTTPException(503, str(e))


@app.post("/api/tailor")
def do_tailor(body: MatchIn):
    return _ai(writer.tailor, body.resume, body.jd)


@app.post("/api/outreach")
def do_outreach(body: OutreachIn):
    return _ai(writer.outreach, body.resume, body.jd, body.company, body.recipient)


@app.get("/api/prep")
def packs():
    return prep.list_packs()


@app.get("/api/prep/{slug}")
def pack(slug: str):
    p = prep.get_pack(slug)
    if p is None:
        raise HTTPException(404, "No saved prep pack for this company yet. Paste candidate experiences to build one.")
    return p


@app.post("/api/prep/extract")
def extract(body: ExtractIn):
    return _ai(prep.extract_pack, body.text, body.company)


@app.post("/api/plan")
def plan(body: PlanIn):
    try:
        return planner.make_plan(body.test_date, body.hours_per_day, [t.model_dump() for t in body.topics], body.today)
    except ValueError as e:
        raise HTTPException(400, str(e))
