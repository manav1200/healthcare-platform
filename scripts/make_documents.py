"""Turn Synthea FHIR bundles into fake clinical PDFs plus ground-truth JSON."""

import json
import random
import re
from pathlib import Path
from xml.sax.saxutils import escape

from faker import Faker
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

FHIR_DIR = Path("data/synthea/fhir")
OUT_PDF = Path("data/synthetic/pdf")
OUT_TRUTH = Path("data/synthetic/ground_truth")
fake = Faker()
Faker.seed(42)
random.seed(42)
styles = getSampleStyleSheet()


def clean(name: str) -> str:
    """Synthea appends digits to names (e.g. Aaron697). Strip them."""
    return re.sub(r"\d+", "", name or "").strip()


def display(res: dict, key: str) -> str:
    concept = res.get(key) or {}
    coding = (concept.get("coding") or [{}])[0]
    return coding.get("display") or concept.get("text") or "Unknown"


def load_patient(path: Path) -> dict | None:
    bundle = json.loads(path.read_text(encoding="utf-8"))
    by_type: dict[str, list[dict]] = {}
    for entry in bundle.get("entry", []):
        res = entry["resource"]
        by_type.setdefault(res["resourceType"], []).append(res)
    if "Patient" not in by_type:
        return None
    p = by_type["Patient"][0]
    name = p["name"][0]
    labs = [
        o
        for o in by_type.get("Observation", [])
        if "valueQuantity" in o
        and any(
            c.get("code") == "laboratory"
            for cat in o.get("category", [])
            for c in cat.get("coding", [])
        )
    ]
    return {
        "patient_id": p["id"],
        "name": f"{clean(' '.join(name.get('given', [])))} {clean(name.get('family', ''))}",
        "birth_date": p.get("birthDate"),
        "gender": p.get("gender"),
        "conditions": [
            {"name": display(c, "code"), "onset": (c.get("onsetDateTime") or "")[:10]}
            for c in by_type.get("Condition", [])
            if display(c, "code") != "Unknown" and "(finding)" not in display(c, "code")
        ][:8],
        "medications": [
            {
                "name": display(m, "medicationCodeableConcept"),
                "date": (m.get("authoredOn") or "")[:10],
            }
            for m in by_type.get("MedicationRequest", [])
        ][:6],
        "labs": [
            {
                "name": display(o, "code"),
                "value": round(o["valueQuantity"]["value"], 2),
                "unit": o["valueQuantity"].get("unit", ""),
                "date": (o.get("effectiveDateTime") or "")[:10],
            }
            for o in labs
        ][-10:],
    }


def header(story: list, title: str, pt: dict) -> None:
    story.append(Paragraph(f"<b>{fake.company()} Medical Center</b>", styles["Title"]))
    story.append(Paragraph(title, styles["Heading2"]))
    info = Table(
        [
            ["Patient:", pt["name"], "DOB:", pt["birth_date"]],
            ["Patient ID:", pt["patient_id"][:8], "Sex:", pt["gender"]],
        ],
        colWidths=[70, 180, 50, 120],
    )
    info.setStyle(
        TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)])
    )
    story.append(info)
    story.append(Spacer(1, 12))


cell_style = ParagraphStyle("cell", parent=styles["Normal"], fontSize=9, leading=11)


def simple_table(rows: list[list[str]], widths: list[int]) -> Table:
    data = [[Paragraph(escape(str(c)), cell_style) for c in row] for row in rows]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return t


def discharge_summary(pt: dict, path: Path) -> None:
    story: list = []
    header(story, "DISCHARGE SUMMARY", pt)
    story.append(Paragraph("Diagnoses", styles["Heading3"]))
    rows = [["Condition", "Onset"]] + [[c["name"], c["onset"]] for c in pt["conditions"]]
    story.append(simple_table(rows, [330, 90]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Medications", styles["Heading3"]))
    for m in pt["medications"]:
        story.append(Paragraph(f"- {m['name']}", styles["Normal"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Assessment", styles["Heading3"]))
    story.append(
        Paragraph(
            "Patient remained stable during the stay. Follow-up with primary care in two weeks. "
            "Return to the emergency department if symptoms worsen.",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 16))
    story.append(Paragraph(f"Attending physician: Dr. {fake.name()}", styles["Normal"]))
    SimpleDocTemplate(str(path), pagesize=A4).build(story)


def prescription(pt: dict, path: Path) -> None:
    story: list = []
    header(story, "PRESCRIPTION", pt)
    rows = [["Medication", "Date", "Sig"]] + [
        [m["name"], m["date"], random.choice(["1 tab daily", "1 tab twice daily", "as needed"])]
        for m in pt["medications"]
    ]
    story.append(simple_table(rows, [260, 80, 100]))
    story.append(Spacer(1, 16))
    story.append(Paragraph(f"Prescriber: Dr. {fake.name()}", styles["Normal"]))
    SimpleDocTemplate(str(path), pagesize=A4).build(story)


def lab_report(pt: dict, path: Path) -> None:
    story: list = []
    header(story, "LABORATORY REPORT", pt)
    rows = [["Test", "Result", "Unit", "Date"]] + [
        [lab["name"], str(lab["value"]), lab["unit"], lab["date"]] for lab in pt["labs"]
    ]
    story.append(simple_table(rows, [220, 70, 70, 80]))
    SimpleDocTemplate(str(path), pagesize=A4).build(story)


def main() -> None:
    OUT_PDF.mkdir(parents=True, exist_ok=True)
    OUT_TRUTH.mkdir(parents=True, exist_ok=True)
    count = 0
    for f in sorted(FHIR_DIR.glob("*.json")):
        if f.name.startswith(("hospitalInformation", "practitionerInformation")):
            continue
        pt = load_patient(f)
        if not pt:
            continue
        pid = pt["patient_id"][:8]
        d = OUT_PDF / pid
        d.mkdir(exist_ok=True)
        discharge_summary(pt, d / "discharge_summary.pdf")
        if pt["medications"]:
            prescription(pt, d / "prescription.pdf")
        if pt["labs"]:
            lab_report(pt, d / "lab_report.pdf")
        (OUT_TRUTH / f"{pid}.json").write_text(json.dumps(pt, indent=2), encoding="utf-8")
        count += 1
        print(f"{pt['name']:<28} -> {pid}")
    print(f"\nDone: {count} patients")


if __name__ == "__main__":
    main()
