from services.ingestion.phi import mask


def test_header_name_masked_by_rule_without_registry():
    out = mask("Patient:  Judson Effertz  DOB:  1950-01-02")
    assert "Judson" not in out and "Effertz" not in out
    assert "[DOB]" in out


def test_doctor_name_masked():
    out = mask("Prescriber:Dr.Wilfredo Gerlach")
    assert "Wilfredo" not in out and "Gerlach" not in out


def test_registry_names_masked_in_free_text():
    out = mask("Seen today with Mr Effertz for review.", known_names=["Effertz"])
    assert "Effertz" not in out


def test_drug_names_survive_masking():
    line = "Acetaminophen 300 MG / Codeine Phosphate 15 MG Oral Tablet"
    out = mask(line)
    assert "Codeine" in out and "Acetaminophen" in out
