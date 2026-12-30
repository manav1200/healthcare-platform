"""Mask PHI before text goes to the LLM, index, or logs.

Layers: (1) structure rules, (2) known names from the patient registry, (3) NER.
"""

import re

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine

_nlp = NlpEngineProvider(
    nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}],
    }
).create_engine()
_analyzer = AnalyzerEngine(nlp_engine=_nlp, supported_languages=["en"])
_anonymizer = AnonymizerEngine()

ENTITIES = ["PERSON", "PHONE_NUMBER", "EMAIL_ADDRESS", "US_SSN"]
DOB_PATTERN = re.compile(r"(DOB:?\s*)\d{4}-\d{2}-\d{2}", re.IGNORECASE)
HEADER_NAME = re.compile(r"(Patient:\s*)(.+?)(\s+DOB\b)", re.IGNORECASE)
DOCTOR = re.compile(r"\b(Dr\.?\s*)([A-Z][A-Za-z'\-]+(?:\s[A-Z][A-Za-z'\-]+){0,2})")
DOSAGE = re.compile(r"\d\s*(mg|mcg|ml|unt|actuat|hr|%)", re.IGNORECASE)


def mask(text: str, known_names: list[str] | None = None) -> str:
    text = DOB_PATTERN.sub(r"\1[DOB]", text)
    text = HEADER_NAME.sub(r"\1<PERSON>\3", text)
    text = DOCTOR.sub(r"\1<PERSON>", text)
    for token in known_names or []:
        text = re.sub(rf"\b{re.escape(token)}\b", "<PERSON>", text, flags=re.IGNORECASE)

    out = []
    for line in text.split("\n"):
        if not line.strip():
            out.append(line)
            continue
        # Medication lines contain dosages; capitalized words there are drugs, not people.
        entities = [e for e in ENTITIES if e != "PERSON"] if DOSAGE.search(line) else ENTITIES
        results = _analyzer.analyze(
            text=line, entities=entities, language="en", score_threshold=0.6
        )
        out.append(_anonymizer.anonymize(text=line, analyzer_results=results).text)
    return "\n".join(out)
