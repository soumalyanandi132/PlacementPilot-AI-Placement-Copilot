"""Day-by-day prep plan up to the test date.

Deterministic (no AI): hours are split across topics by weight, the first days build
basics, every day starts with a short timed drill, and the last day is a full mock test
plus revision, never new topics.
"""
from __future__ import annotations

import datetime as dt
import math

DRILL_MIN = 20          # daily timed warm-up, minutes
MOCK_MIN = 60           # full mock on the last day


def make_plan(test_date: str, hours_per_day: float, topics: list[dict], today: str | None = None) -> dict:
    """topics: [{"topic": str, "weight": 1-5}]. Returns {"days": [...], "summary": {...}}."""
    start = dt.date.fromisoformat(today) if today else dt.date.today()
    end = dt.date.fromisoformat(test_date)
    n_days = (end - start).days            # study days before the test day
    if n_days < 1:
        raise ValueError("The test date must be after today.")
    if not topics:
        raise ValueError("Add at least one topic.")
    hours_per_day = max(0.5, min(float(hours_per_day), 14))
    day_min = int(hours_per_day * 60)

    topics = sorted(({"topic": t["topic"], "weight": max(1, min(5, int(t.get("weight", 3))))} for t in topics),
                    key=lambda t: -t["weight"])
    study_days = n_days - 1 if n_days > 1 else 1          # keep the last day for mock + revision
    study_min = study_days * max(0, day_min - DRILL_MIN)
    total_w = sum(t["weight"] for t in topics)
    for t in topics:
        t["minutes"] = max(30, int(study_min * t["weight"] / total_w)) if study_min else 0
        t["left"] = t["minutes"]

    days = []
    queue = list(topics)
    for i in range(n_days):
        date = start + dt.timedelta(days=i)
        last = (i == n_days - 1) and n_days > 1
        blocks = [{"what": "Timed drill (speed maths / aptitude)", "minutes": min(DRILL_MIN, day_min)}]
        if last:
            blocks.append({"what": "Full mock test under real timing", "minutes": min(MOCK_MIN, max(0, day_min - DRILL_MIN))})
            rest = day_min - sum(b["minutes"] for b in blocks)
            if rest > 0:
                blocks.append({"what": "Review mistakes from the mock and revise formula sheets", "minutes": rest})
        else:
            free = day_min - blocks[0]["minutes"]
            # at most 3 topics a day; heavier topics first, rotating so each topic recurs
            todays = [t for t in queue if t["left"] > 0][:3]
            for j, t in enumerate(todays):
                share = min(t["left"], free // (len(todays) - j))
                if share <= 0:
                    continue
                kind = "Learn + practise" if t["left"] == t["minutes"] else "Practise + review mistakes"
                blocks.append({"what": f"{kind}: {t['topic']}", "minutes": share})
                t["left"] -= share
                free -= share
            queue = queue[len(todays):] + queue[:len(todays)]   # rotate topics across days
            if free > 0:
                blocks.append({"what": "Mixed practice set (all topics)", "minutes": free})
        days.append({"date": date.isoformat(), "day": i + 1, "blocks": blocks,
                     "total_minutes": sum(b["minutes"] for b in blocks)})
    return {"days": days, "summary": {"days": n_days, "hours_per_day": hours_per_day, "test_date": test_date,
                                      "topics": [{"topic": t["topic"], "weight": t["weight"], "minutes": t["minutes"]}
                                                 for t in topics]}}
