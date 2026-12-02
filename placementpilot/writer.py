"""AI writing: tailored resume bullets and outreach messages.

Rule for both: use only facts that are in the resume. After the model answers, every
number and every skill in its output is checked against the resume, and anything the
resume doesn't support is flagged, so made-up claims can't slip through silently.
"""
from __future__ import annotations

from . import resume as rs, skills as sk
from .llm import LLM

TAILOR_SYSTEM = """You help a student tailor their resume to one job.
Rules:
- Use ONLY facts, numbers, tools and results that appear in the resume. Never invent experience,
  numbers, employers, tools or results. If the job asks for something the resume doesn't show, do not claim it.
- Rewrite existing bullets so the most relevant ones come first and use the job's wording where it is honest.
- Plain, specific English. Start bullets with a verb. No buzzwords, no em dashes.
Return JSON: {"summary": "2-sentence profile summary for this job",
 "bullets": [{"project": "...", "original": "...", "tailored": "..."}],
 "reorder": ["project names, most relevant first"],
 "gaps_to_address": ["skills the job wants that the resume does not show, with one honest way to show each"]}"""

OUTREACH_SYSTEM = """You write short outreach messages for a student applying to a job.
Rules: use only facts from the resume; never invent experience or mutual connections. Sound like a polite,
specific student, not a template. No em dashes. Mention one or two concrete, relevant things from the resume.
Ask for one clear thing (a referral, a short call, or for the application to be considered).
Return JSON: {"email_subject": "...", "email": "under 130 words",
 "linkedin_note": "under 300 characters (LinkedIn connection note limit)", "follow_up": "under 60 words, for 5-7 days later"}"""


def check_claims(resume_text: str, output_text: str) -> dict:
    """Numbers and skills in the model's output that the resume doesn't contain."""
    have_nums = rs.numbers(resume_text)
    have_skills = set(sk.extract(resume_text))
    bad_nums = sorted(n for n in rs.numbers(output_text) if n not in have_nums and len(n) > 1)  # single digits ("2 projects") are too common to flag
    bad_skills = sorted(s for s in sk.extract(output_text) if s not in have_skills)
    return {"unsupported_numbers": bad_nums, "unsupported_skills": bad_skills,
            "ok": not bad_nums and not bad_skills}


def tailor(resume_text: str, jd: str, llm: LLM) -> dict:
    out = llm.complete_json(TAILOR_SYSTEM, f"RESUME:\n{resume_text[:12000]}\n\nJOB DESCRIPTION:\n{jd[:8000]}",
                            temperature=0.2, max_tokens=2500)
    generated = " ".join([out.get("summary", "")] + [b.get("tailored", "") for b in out.get("bullets", [])])
    out["check"] = check_claims(resume_text, generated)
    out["model"] = llm.last_model
    return out


def outreach(resume_text: str, jd: str, company: str, recipient: str, llm: LLM) -> dict:
    prompt = (f"COMPANY: {company or 'not given'}\nRECIPIENT: {recipient or 'a recruiter or employee there'}\n\n"
              f"RESUME:\n{resume_text[:10000]}\n\nJOB DESCRIPTION:\n{jd[:6000]}")
    out = llm.complete_json(OUTREACH_SYSTEM, prompt, temperature=0.5, max_tokens=1200)
    generated = " ".join(str(out.get(k, "")) for k in ("email", "linkedin_note", "follow_up"))
    out["check"] = check_claims(resume_text, generated)
    out["model"] = llm.last_model
    return out
