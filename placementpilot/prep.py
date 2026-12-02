"""Company prep packs: test format, past questions, interview rounds and topics.

Curated packs live in data/prep/<slug>.json and are written from public candidate
reports, with sources listed. For any other company, the user pastes candidate
experiences (from GeeksforGeeks, LeetCode Discuss, Glassdoor, seniors' notes) and the
model turns them into the same structure, quoting only what the text says.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .llm import LLM

PREP_DIR = Path(__file__).resolve().parent.parent / "data" / "prep"

EXTRACT_SYSTEM = """You turn candidates' written interview experiences into a prep pack.
Use ONLY what the pasted text says. If something isn't mentioned, use null or an empty list. Do not guess
numbers (question counts, minutes, cutoffs). Copy real example questions exactly as written.
Return JSON:
{"company": "...", "role": "...",
 "online_test": {"sections": [{"name": "...", "questions": number or null, "minutes": number or null,
   "format": "MCQ/typed/coding/...", "topics": ["..."]}], "negative_marking": "yes/no/unknown", "notes": ["..."]},
 "rounds": [{"name": "...", "what_happens": "..."}],
 "past_questions": [{"round": "...", "question": "..."}],
 "topics": [{"topic": "...", "weight": 1-5 (how often it appears in the text)}],
 "tips": ["..."]}"""


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def list_packs() -> list[dict]:
    out = []
    for p in sorted(PREP_DIR.glob("*.json")):
        d = json.loads(p.read_text())
        out.append({"slug": p.stem, "company": d["company"], "role": d.get("role")})
    return out


def get_pack(slug: str) -> dict | None:
    p = PREP_DIR / f"{slugify(slug)}.json"
    return json.loads(p.read_text()) if p.exists() else None


def extract_pack(text: str, company: str, llm: LLM) -> dict:
    out = llm.complete_json(EXTRACT_SYSTEM, f"COMPANY: {company}\n\nCANDIDATE EXPERIENCES:\n{text[:20000]}",
                            temperature=0.1, max_tokens=3000)
    out["sources"] = ["Pasted by the user"]
    out["model"] = llm.last_model
    return out
