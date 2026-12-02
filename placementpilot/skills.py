"""Skill dictionary and extraction.

Matching is done with a fixed list of skills and their aliases instead of an LLM, so the
fit score is the same every time, can be explained line by line, and can never invent a skill.
"""
from __future__ import annotations

import re

# canonical name -> (category, aliases). Aliases are matched as whole words, case-insensitive.
SKILLS: dict[str, tuple[str, list[str]]] = {
    # programming
    "Python": ("Programming", ["python"]),
    "SQL": ("Data", ["sql", "postgresql", "postgres", "mysql", "sqlite", "t-sql", "pl/sql"]),
    "Java": ("Programming", ["java"]),
    "C++": ("Programming", ["c\\+\\+", "cpp"]),
    "C": ("Programming", ["c programming", "c language", "embedded c"]),
    "JavaScript": ("Programming", ["javascript", "js", "node\\.?js", "typescript"]),
    "R": ("Programming", ["r programming", "r language", "rstudio"]),
    "Go": ("Programming", ["golang"]),
    "Bash": ("Programming", ["bash", "shell scripting"]),
    "Verilog": ("Hardware", ["verilog", "systemverilog", "vhdl"]),
    "MATLAB": ("Programming", ["matlab"]),
    # data and analytics
    "Excel": ("Data", ["excel", "ms excel", "spreadsheets?", "google sheets", "vlookup", "pivot tables?"]),
    "Power BI": ("Data", ["power ?bi"]),
    "Tableau": ("Data", ["tableau"]),
    "Looker": ("Data", ["looker", "looker studio", "data studio"]),
    "pandas": ("Data", ["pandas"]),
    "NumPy": ("Data", ["numpy"]),
    "Statistics": ("Data", ["statistics", "statistical", "hypothesis testing", "regression", "probability"]),
    "A/B testing": ("Product", ["a/b test(ing|s)?", "ab test(ing|s)?", "experimentation", "split test(ing)?"]),
    "Data visualization": ("Data", ["data visuali[sz]ation", "dashboards?"]),
    "Data analysis": ("Data", ["data analysis", "analy[sz]e data", "analytical skills", "data analytics", "analytics"]),
    "Forecasting": ("Data", ["forecast(ing)?", "time series"]),
    "Google Analytics": ("Product", ["google analytics", "ga4", "mixpanel", "amplitude", "clevertap"]),
    "ETL": ("Data", ["etl", "data pipelines?", "airflow"]),
    # ML / AI
    "Machine learning": ("AI", ["machine learning", "ml", "scikit-learn", "sklearn"]),
    "Deep learning": ("AI", ["deep learning", "pytorch", "tensorflow", "keras", "neural networks?"]),
    "NLP": ("AI", ["nlp", "natural language processing", "spacy", "nltk"]),
    "LLMs": ("AI", ["llms?", "large language models?", "generative ai", "genai", "gpt", "gemini", "prompt engineering"]),
    "RAG": ("AI", ["rag", "retrieval[- ]augmented", "vector databases?", "pinecone", "langchain"]),
    "Computer vision": ("AI", ["computer vision", "opencv", "object detection"]),
    # engineering
    "REST APIs": ("Engineering", ["rest(ful)? apis?", "apis?", "fastapi", "flask", "django", "express"]),
    "Git": ("Engineering", ["git", "github", "gitlab", "version control"]),
    "Docker": ("Engineering", ["docker", "containers?", "kubernetes", "k8s"]),
    "Cloud": ("Engineering", ["aws", "azure", "gcp", "google cloud", "cloud"]),
    "Linux": ("Engineering", ["linux", "unix"]),
    "CI/CD": ("Engineering", ["ci/cd", "github actions", "jenkins", "continuous integration"]),
    "Testing": ("Engineering", ["unit tests?", "pytest", "testing", "test automation"]),
    "DSA": ("Engineering", ["data structures", "algorithms", "dsa", "leetcode", "competitive programming"]),
    "OOP": ("Engineering", ["oop", "object[- ]oriented"]),
    "DBMS": ("Engineering", ["dbms", "database management", "databases?"]),
    "Operating systems": ("Engineering", ["operating systems?", "os concepts"]),
    "Networking": ("Engineering", ["computer networks?", "networking", "tcp/ip", "dns"]),
    "Troubleshooting": ("Engineering", ["troubleshoot(ing)?", "debug(ging)?", "root cause"]),
    # product and business
    "Product sense": ("Product", ["product sense", "product thinking", "product management", "product manager", "roadmaps?"]),
    "PRD writing": ("Product", ["prds?", "product requirements?", "requirement documents?", "user stories"]),
    "User research": ("Product", ["user research", "user interviews?", "personas?", "customer interviews?", "usability"]),
    "Metrics": ("Product", ["metrics", "kpis?", "north star", "funnels?", "retention", "conversion", "cohorts?"]),
    "Market research": ("Business", ["market research", "market sizing", "tam", "competitive analysis", "competitor analysis"]),
    "Go-to-market": ("Business", ["go[- ]to[- ]market", "gtm", "pricing"]),
    "Marketing": ("Business", ["marketing", "seo", "content marketing", "social media", "campaigns?", "branding"]),
    "Sales": ("Business", ["sales", "business development", "lead generation", "b2b"]),
    "Finance": ("Business", ["finance", "financial markets?", "trading", "derivatives", "futures", "equities", "stock market"]),
    "Quantitative": ("Business", ["quantitative", "quant", "mental math", "aptitude", "numerical"]),
    # soft skills that JDs often require
    "Communication": ("Soft skills", ["communication(?! engineering)(?! and electronics)", "presentation", "storytelling", "written and verbal"]),
    "Stakeholder management": ("Soft skills", ["stakeholders?", "cross[- ]functional", "collaborat(e|ion)"]),
    "Problem solving": ("Soft skills", ["problem[- ]solving", "first principles", "structured thinking"]),
    "Leadership": ("Soft skills", ["leadership", "led a team", "team lead", "ownership"]),
}

_PATTERNS = {name: re.compile(r"(?<![\w+#/])(" + "|".join(aliases) + r")(?![\w+#])", re.I)
             for name, (_, aliases) in SKILLS.items()}

CATEGORY = {name: cat for name, (cat, _) in SKILLS.items()}


def extract(text: str) -> dict[str, int]:
    """Skills mentioned in `text`, with how many times each was mentioned."""
    found = {}
    for name, pat in _PATTERNS.items():
        n = len(pat.findall(text or ""))
        if n:
            found[name] = n
    return found
