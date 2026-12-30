from services.ingestion.chunk import chunk_page

SAMPLE = """Patient: Jane Doe
DISCHARGE SUMMARY
Diagnoses
Essential hypertension 2010-01-02
Type 2 diabetes mellitus 2012-05-06
Medications
- Metformin 500 MG Oral Tablet
- Lisinopril 10 MG Oral Tablet
Assessment
Patient remained stable during the stay and was discharged home."""


def test_sections_are_split_on_headings():
    sections = {c["section"] for c in chunk_page(SAMPLE, page=1)}
    assert {"diagnoses", "medications", "assessment"} <= sections


def test_chunks_carry_page_number():
    assert all(c["page"] == 3 for c in chunk_page(SAMPLE, page=3))
