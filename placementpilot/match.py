"""Fit score between a resume and a job description.

fit = 75% x weighted skill coverage + 25% x text similarity

* Skill coverage: which skills the JD asks for are found in the resume. Skills in the
  "requirements / must have" part of the JD count twice as much as "nice to have" ones.
* Text similarity: cosine similarity of word counts (stop words removed), so the
  score also reflects overlap in domain words that are not in the skill list.

Every part of the score is returned, so the user can see exactly why they got it.
"""
from __future__ import annotations

import math
import re
from collections import Counter

from . import skills as sk

PREFERRED_HEADINGS = re.compile(r"(nice[- ]to[- ]have|good[- ]to[- ]have|preferred|bonus|plus points?|added advantage|desirable)", re.I)
REQUIRED_HEADINGS = re.compile(r"(requirements?|must[- ]have|required|qualifications?|what you('ll)? need|skills needed|eligibility|who you are)", re.I)

STOP = set("""a an the and or of to in for on with at by from as is are be this that it you your we our will
can have has should must able who what which their they them i me my us into about across over such using use
work working role team teams company job candidate candidates experience years year strong good ability skills
skill knowledge understanding etc also well new other more any all including within per""".split())


def split_jd(jd: str) -> tuple[str, str]:
    """Split a JD into (required part, preferred part) using its headings.

    Lines after a "nice to have / preferred" heading are preferred until another
    "requirements" heading appears. Everything else is treated as required.
    """
    req, pref, mode = [], [], "req"
    for line in jd.splitlines():
        short = len(line.strip()) < 60
        if short and PREFERRED_HEADINGS.search(line):
            mode = "pref"
        elif short and REQUIRED_HEADINGS.search(line):
            mode = "req"
        elif PREFERRED_HEADINGS.search(line) and mode == "req":
            pref.append(line)          # a single "X is a plus" line
            continue
        (pref if mode == "pref" else req).append(line)
    return "\n".join(req), "\n".join(pref)


def words(text: str) -> Counter:
    return Counter(w for w in re.findall(r"[a-z][a-z+#/.-]{1,}", (text or "").lower()) if w not in STOP)


def cosine(a: Counter, b: Counter) -> float:
    common = set(a) & set(b)
    num = sum(a[w] * b[w] for w in common)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def fit(resume: str, jd: str) -> dict:
    req_text, pref_text = split_jd(jd)
    req = sk.extract(req_text)
    pref = {k: v for k, v in sk.extract(pref_text).items() if k not in req}
    have = sk.extract(resume)

    weights = {**{s: 2.0 for s in req}, **{s: 1.0 for s in pref}}
    total = sum(weights.values())
    got = sum(w for s, w in weights.items() if s in have)
    coverage = got / total if total else 0.0
    sim = cosine(words(resume), words(jd))
    # Raw cosine between a resume and a JD rarely exceeds ~0.5, so scale it to 0-1 for the blend.
    sim_scaled = min(1.0, sim / 0.5)
    score = round(100 * (0.75 * coverage + 0.25 * sim_scaled))

    def rows(names):
        return [{"skill": s, "category": sk.CATEGORY[s]} for s in sorted(names, key=lambda x: (sk.CATEGORY[x], x))]

    verdict = ("Strong fit: apply" if score >= 70 else "Good fit: apply and close the gaps in your resume"
               if score >= 50 else "Stretch: apply only if you can show the missing skills")
    return {
        "score": score,
        "verdict": verdict,
        "coverage_pct": round(100 * coverage),
        "text_similarity": round(sim, 3),
        "matched_required": rows([s for s in req if s in have]),
        "missing_required": rows([s for s in req if s not in have]),
        "matched_preferred": rows([s for s in pref if s in have]),
        "missing_preferred": rows([s for s in pref if s not in have]),
        "extra_resume_skills": rows([s for s in have if s not in req and s not in pref]),
        "formula": "75% weighted skill coverage (required x2, preferred x1) + 25% text similarity",
    }
