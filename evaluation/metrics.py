"""Shared matching and ground-truth cleaning for extraction evaluation."""

import re

from rapidfuzz import fuzz

THRESHOLD = 85
NON_DIAGNOSES = ("(situation)", "(person)", "(finding)", "(morphologic abnormality)")


def norm(s: str) -> str:
    s = re.sub(r"\(.*?\)", "", s.lower())
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def in_text(term: str, text: str) -> bool:
    return fuzz.partial_ratio(norm(term), norm(text)) >= THRESHOLD


def in_list(term: str, found: list[str]) -> bool:
    return any(fuzz.token_set_ratio(norm(term), norm(f)) >= THRESHOLD for f in found)


def _dedupe(names: list[str]) -> list[str]:
    seen, out = set(), []
    for n in names:
        key = norm(n)
        if key and key not in seen:
            seen.add(key)
            out.append(n)
    return out


def clean_truth(truth: dict) -> dict[str, list[str]]:
    dx = [c["name"] for c in truth["conditions"] if not c["name"].lower().endswith(NON_DIAGNOSES)]
    rx = [m["name"] for m in truth["medications"] if m["name"] != "Unknown"]
    return {"diagnoses": _dedupe(dx), "medications": _dedupe(rx)}
