from pydantic import BaseModel, Field


class Diagnosis(BaseModel):
    name: str
    onset: str | None = None


class Medication(BaseModel):
    name: str
    dose: str | None = None


class LabResult(BaseModel):
    name: str
    value: float | None = None
    unit: str | None = None
    date: str | None = None


class ClinicalExtraction(BaseModel):
    diagnoses: list[Diagnosis] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    lab_results: list[LabResult] = Field(default_factory=list)
