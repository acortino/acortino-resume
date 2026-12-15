from __future__ import annotations

import argparse
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "resume-data.yml"
TEMPLATE_DIR = ROOT / "templates"
BUILD_DIR = ROOT / "build"

LABELS = {
    "en": {
        "document": "Resume", "footer": "RESUME",
        "summary": "Summary", "skills": "Technical Skills",
        "core": "Core expertise", "experience": "Professional Experience",
        "projects": "Selected Projects", "project": "Selected project",
        "education": "Education", "languages": "Languages",
        "education_languages": "Education & languages",
        "technologies": "Technologies", "stack": "Stack",
        "personal_project": "PERSONAL PROJECT",
        "discipline": "SOFTWARE ENGINEERING",
        "backend": "BACKEND", "distributed": "DISTRIBUTED SYSTEMS",
        "real_time": "REAL-TIME",
        "keywords": "resume, software engineer, backend, distributed systems, real-time systems",
    },
    "fr": {
        "document": "CV", "footer": "CV",
        "summary": "Profil", "skills": "Compétences techniques",
        "core": "Compétences clés", "experience": "Expérience professionnelle",
        "projects": "Projets sélectionnés", "project": "Projet sélectionné",
        "education": "Formation", "languages": "Langues",
        "education_languages": "Formation et langues",
        "technologies": "Technologies", "stack": "Technologies",
        "personal_project": "PROJET PERSONNEL",
        "discipline": "GÉNIE LOGICIEL",
        "backend": "BACKEND", "distributed": "SYSTÈMES DISTRIBUÉS",
        "real_time": "TEMPS RÉEL",
        "keywords": "CV, ingénieur logiciel, backend, systèmes distribués, temps réel",
    },
}

LATEX_REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def latex_escape(value: Any) -> str:
    """Escape user-controlled YAML text before injecting it into LaTeX."""
    if value is None:
        return ""
    text = str(value)
    # Normalize a few typography characters that can be annoying with pdflatex.
    text = (
        text.replace("’", "'")
        .replace("‘", "'")
        .replace("“", '"')
        .replace("”", '"')
        .replace("–", "--")
        .replace("—", "---")
    )
    return "".join(LATEX_REPLACEMENTS.get(ch, ch) for ch in text)


def url_value(value: Any) -> str:
    """Keep URLs mostly raw for href arguments, while removing accidental spaces."""
    if value is None:
        return ""
    return str(value).strip().replace(" ", "%20")


def display_url(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    text = re.sub(r"^https?://", "", text)
    return text.rstrip("/")



LANGUAGES = ("en", "fr")
MONTHS = {
    "en": ("Jan.", "Feb.", "Mar.", "Apr.", "May", "Jun.", "Jul.", "Aug.", "Sep.", "Oct.", "Nov.", "Dec."),
    "fr": ("Janv.", "Févr.", "Mars", "Avr.", "Mai", "Juin", "Juil.", "Août", "Sept.", "Oct.", "Nov.", "Déc."),
}
REQUIRED_TRANSLATIONS = {"title", "summary", "role", "category", "diploma", "language"}


def format_period(value, language, path):
    if not isinstance(value, dict) or set(value) != {"from", "to"}:
        raise ValueError(f"{path}: dates must contain 'from' and 'to'")
    start, end = value["from"], value["to"]

    def format_date(date):
        if not isinstance(date, str) or not re.fullmatch(r"\d{4}(?:-(?:0[1-9]|1[0-2]))?", date):
            raise ValueError(f"{path}: invalid date {date!r}; use quoted YYYY or YYYY-MM")
        if len(date) == 4:
            return date
        year, month = date.split("-")
        return f"{MONTHS[language][int(month)-1]} {year}"

    first = format_date(start)
    last = format_date(end) if end is not None else {"en": "Present", "fr": "Aujourd'hui"}[language]
    if end is not None and (len(start) != len(end) or start > end):
        raise ValueError(f"{path}: dates must be ordered and use matching precision")
    separator = " - " if len(start) == 4 else " -- "
    return first + separator + last


def localize(value, language, path="resume", field=None):
    if language not in LANGUAGES:
        raise ValueError(f"Unknown language: {language}")
    if field == "dates":
        return format_period(value, language, path)
    if isinstance(value, dict) and set(value) & set(LANGUAGES):
        if set(value) != set(LANGUAGES):
            raise ValueError(f"{path}: translation requires exactly en and fr")
        for lang in LANGUAGES:
            if not isinstance(value[lang], str) or not value[lang].strip():
                raise ValueError(f"{path}.{lang}: translation must be nonempty text")
        return value[language]
    if field in REQUIRED_TRANSLATIONS or field == "bullet":
        raise ValueError(f"{path}: expected an en/fr translation mapping")
    if isinstance(value, dict):
        return {key: localize(item, language, f"{path}.{key}", key) for key, item in value.items()}
    if isinstance(value, list):
        return [localize(item, language, f"{path}[{i}]", "bullet" if field == "bullets" else None) for i, item in enumerate(value)]
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description="Render localized resume templates.")
    parser.add_argument("--language", choices=["en", "fr", "all"], default="all")
    args = parser.parse_args()
    BUILD_DIR.mkdir(exist_ok=True)

    env = Environment(
        loader=FileSystemLoader(str(TEMPLATE_DIR)),
        autoescape=False,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        comment_start_string="((*#",
        comment_end_string="#*))",
    )
    env.filters["latex"] = latex_escape
    env.filters["url"] = url_value
    env.filters["display_url"] = display_url

    with DATA_FILE.open("r", encoding="utf-8") as f:
        source = yaml.safe_load(f)

    # Validate both languages even when only one is selected.
    localized = {language: localize(source, language) for language in LANGUAGES}
    languages = LANGUAGES if args.language == "all" else [args.language]
    outputs = {}
    for language in languages:
        data = localized[language]
        data.setdefault("last_updated", datetime.now(timezone.utc).strftime("%B %Y"))
        suffix = "" if language == "en" else f"-{language}"
        for variant in ["design", "ats"]:
            template = env.get_template(f"resume-{variant}.tex.j2")
            outputs[f"resume-{variant}{suffix}.tex"] = template.render(
                **data, locale=language, labels=LABELS[language]
            )

    for filename, output in outputs.items():
        (BUILD_DIR / filename).write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
