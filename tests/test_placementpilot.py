import json

import pytest
from fastapi.testclient import TestClient

import app as appmod
from placementpilot import match, planner, prep, resume as rs, skills as sk, writer
from placementpilot.llm import LLM, LLMError, parse_json

RESUME = """Harsh Jindal. B.Tech ECE. Skills: Python, SQL, pandas, Power BI, Git.
QueueLess: analysed 135,356 orders; forecast cut sold-out units by 16%. Wrote a PRD with metrics and an A/B test plan.
Interview Mate: RAG with Pinecone and Gemini, FastAPI backend."""

JD = """Product Analyst
Requirements:
- Strong SQL and Excel
- Experience with A/B testing and product metrics
- Python for data analysis
Nice to have:
- Tableau or Power BI
- Exposure to machine learning"""


# ---------- skills ----------
def test_aliases_map_to_one_skill():
    found = sk.extract("Worked with MySQL and PostgreSQL; built dashboards in Power BI.")
    assert "SQL" in found and found["SQL"] == 2
    assert "Power BI" in found


def test_no_false_match_inside_words():
    assert "Go" not in sk.extract("I want to go to the market")      # 'go' alone isn't Golang
    assert "R" not in sk.extract("Our team")


# ---------- match ----------
def test_split_jd_sections():
    req, pref = match.split_jd(JD)
    assert "SQL" in req and "Tableau" in pref and "Tableau" not in req


def test_fit_lists_matched_and_missing():
    m = match.fit(RESUME, JD)
    have = {x["skill"] for x in m["matched_required"]}
    miss = {x["skill"] for x in m["missing_required"]}
    assert {"SQL", "Python", "A/B testing"} <= have
    assert "Excel" in miss
    assert any(x["skill"] == "Power BI" for x in m["matched_preferred"])
    assert any(x["skill"] == "Machine learning" for x in m["missing_preferred"])
    assert 0 <= m["score"] <= 100


def test_more_matching_skills_means_higher_score():
    weak = match.fit("I like painting and cooking. " * 5, JD)["score"]
    strong = match.fit(RESUME + " Excel, Tableau, machine learning", JD)["score"]
    assert strong > match.fit(RESUME, JD)["score"] > weak


def test_fit_is_deterministic():
    assert match.fit(RESUME, JD) == match.fit(RESUME, JD)


# ---------- claim checking ----------
def test_check_flags_invented_numbers_and_skills():
    c = writer.check_claims(RESUME, "Analysed 135,356 orders and cut costs by 40% using Tableau.")
    assert c["unsupported_numbers"] == ["40"]
    assert c["unsupported_skills"] == ["Tableau"]
    assert not c["ok"]


def test_check_passes_supported_text():
    assert writer.check_claims(RESUME, "Forecast cut sold-out units by 16% using Python and SQL.")["ok"]


def test_numbers_normalised():
    assert rs.numbers("1,200 orders and 7.7x faster") == {"1200", "7.7"}


# ---------- planner ----------
TOPICS = [{"topic": "Speed maths", "weight": 5}, {"topic": "Probability", "weight": 3}, {"topic": "HR", "weight": 1}]


def test_plan_covers_every_day_and_respects_hours():
    p = planner.make_plan("2026-12-08", 2, TOPICS, today="2026-12-01")
    assert len(p["days"]) == 7
    assert all(d["total_minutes"] == 120 for d in p["days"])


def test_last_day_is_mock_not_new_topics():
    p = planner.make_plan("2026-12-08", 3, TOPICS, today="2026-12-01")
    last = " ".join(b["what"] for b in p["days"][-1]["blocks"])
    assert "mock" in last.lower() and "Learn" not in last


def test_heavier_topics_get_more_time():
    mins = {t["topic"]: t["minutes"] for t in planner.make_plan("2026-12-15", 3, TOPICS, today="2026-12-01")["summary"]["topics"]}
    assert mins["Speed maths"] > mins["Probability"] > mins["HR"]


def test_plan_rejects_past_dates():
    with pytest.raises(ValueError):
        planner.make_plan("2026-11-01", 2, TOPICS, today="2026-12-01")


# ---------- prep packs ----------
def test_curated_packs_are_valid_and_sourced():
    packs = prep.list_packs()
    assert packs
    for p in packs:
        d = prep.get_pack(p["slug"])
        assert d["sources"] and d["online_test"]["sections"] and d["topics"]
        assert all(1 <= t["weight"] <= 5 for t in d["topics"])


# ---------- LLM helpers ----------
def test_parse_json_handles_fences():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_llm_without_key_raises_clear_error():
    with pytest.raises(LLMError, match="GEMINI_API_KEY"):
        LLM(api_key="").complete("s", "p")


# ---------- API ----------
class FakeLLM:
    ready = True
    last_model = "fake"

    def complete_json(self, system, prompt, **kw):
        if "tailor" in system:
            return {"summary": "Analyst who cut sold-out units by 16% with Python.",
                    "bullets": [{"project": "QueueLess", "original": "x", "tailored": "Built forecasts in Python and Tableau, saving 25%."}],
                    "reorder": ["QueueLess"], "gaps_to_address": ["Excel"]}
        return {"email_subject": "Hi", "email": "I analysed 135,356 orders.", "linkedin_note": "Hi", "follow_up": "Hi"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(appmod, "llm", FakeLLM())
    return TestClient(appmod.app)


def test_api_match(client):
    r = client.post("/api/match", json={"resume": RESUME, "jd": JD})
    assert r.status_code == 200 and "score" in r.json()


def test_api_tailor_flags_invented_claims(client):
    out = client.post("/api/tailor", json={"resume": RESUME, "jd": JD}).json()
    assert out["check"]["unsupported_numbers"] == ["25"]
    assert out["check"]["unsupported_skills"] == ["Tableau"]


def test_api_outreach_ok(client):
    out = client.post("/api/outreach", json={"resume": RESUME, "jd": JD, "company": "HungerBox"}).json()
    assert out["check"]["ok"]


def test_api_rejects_non_pdf(client):
    r = client.post("/api/resume/pdf", files={"file": ("a.pdf", b"hello", "application/pdf")})
    assert r.status_code == 400


def test_api_prep_and_plan(client):
    assert client.get("/api/prep/futures-first").status_code == 200
    assert client.get("/api/prep/unknown-co").status_code == 404
    r = client.post("/api/plan", json={"test_date": "2026-12-08", "hours_per_day": 2, "topics": TOPICS, "today": "2026-12-01"})
    assert r.status_code == 200 and len(r.json()["days"]) == 7


def test_api_ai_off_gives_503(monkeypatch):
    monkeypatch.setattr(appmod, "llm", LLM(api_key=""))
    r = TestClient(appmod.app).post("/api/tailor", json={"resume": RESUME, "jd": JD})
    assert r.status_code == 503 and "GEMINI_API_KEY" in r.json()["detail"]


def test_ece_degree_is_not_communication_skill():
    assert "Communication" not in sk.extract("B.Tech in Electronics and Communication Engineering")
    assert "Communication" in sk.extract("Strong communication skills")
