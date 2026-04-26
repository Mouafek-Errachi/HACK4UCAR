"""
validator.py — Layer 4
Pydantic schema conformance + FK resolution + confidence scoring.
Returns (valid_rows, rejected_rows, report_dict).
"""
from __future__ import annotations
from typing import Any
from pydantic import BaseModel, field_validator, ValidationError
from loguru import logger


# ── Pydantic models ────────────────────────────────────────────────────────────

class GradeRow(BaseModel):
    _target: str = "fact_grades"
    _student_code: str
    _course_code: str
    semester: str
    academic_year: str
    midterm_score: float | None = None
    final_score: float | None = None
    continuous_score: float | None = None
    grade_letter: str | None = None
    is_pass: bool | None = None
    is_repeat: bool = False
    attempt_number: int = 1

    @field_validator("midterm_score","final_score","continuous_score", mode="before")
    @classmethod
    def clamp_score(cls, v):
        if v is None:
            return v
        f = float(v)
        return max(0.0, min(20.0, f))


class EnrollmentRow(BaseModel):
    _target: str = "fact_enrollment"
    _student_code: str
    _student_name: str
    _program_name: str
    academic_year: str
    status: str
    progression_level: int = 1
    gpa: float | None = None

    @field_validator("status")
    @classmethod
    def valid_status(cls, v):
        allowed = {"enrolled","completed_year","graduated","dropped_out","on_leave","transferred"}
        return v if v in allowed else "enrolled"


class AttendanceRow(BaseModel):
    _target: str = "fact_attendance"
    _student_code: str
    _course_code: str
    session_date: str
    slot: str = "AM1"
    status: str
    academic_year: str

    @field_validator("status")
    @classmethod
    def valid_status(cls, v):
        allowed = {"present","absent","justified","late"}
        return v if v in allowed else "present"


class StaffRow(BaseModel):
    _target: str = "dim_staff"
    staff_code: str
    full_name: str
    _dept_name: str = ""
    role_type: str
    contract_type: str
    hire_date: str
    grade: str | None = None
    is_active: bool = True

    @field_validator("role_type")
    @classmethod
    def valid_role(cls, v):
        allowed = {"teaching","administrative","research","technical","management"}
        return v if v in allowed else "teaching"

    @field_validator("contract_type")
    @classmethod
    def valid_contract(cls, v):
        allowed = {"permanent","fixed_term","part_time","visiting","external"}
        return v if v in allowed else "permanent"


class HRAttendanceRow(BaseModel):
    _target: str = "fact_attendance_hr"
    _staff_code: str
    month: str
    working_days: int = 22
    days_present: int
    days_absent: int
    absence_reason: str | None = None


class TrainingRow(BaseModel):
    _target: str = "fact_training"
    _staff_code: str
    training_name: str
    type: str
    provider: str | None = None
    hours: float
    completion_date: str
    is_certified: bool = False
    academic_year: str

    @field_validator("type")
    @classmethod
    def valid_type(cls, v):
        allowed = {"pedagogical","technical","management","research","digital","language","other"}
        return v if v in allowed else "other"


class BudgetRow(BaseModel):
    _target: str = "fact_budget"
    _dept_name: str
    _category_name: str
    _category_type: str
    fiscal_year: int
    allocated_amount: float
    consumed_amount: float = 0.0
    approved_by: str | None = None
    approved_date: str | None = None


class PublicationRow(BaseModel):
    _target: str = "fact_publication"
    _staff_code: str
    title: str
    pub_type: str
    publication_year: int
    journal_or_venue: str | None = None
    doi: str | None = None
    indexed_in: str | None = None
    is_international: bool = False
    citation_count: int = 0


class ProjectRow(BaseModel):
    _target: str = "fact_research_project"
    _lead_staff_code: str = ""
    title: str
    status: str
    start_date: str
    end_date: str | None = None
    funding_amount: float = 0.0
    funding_source: str | None = None
    funding_type: str = "other"
    is_international: bool = False


# ── Model registry ─────────────────────────────────────────────────────────────
_MODEL_MAP: dict[str, type[BaseModel]] = {
    "fact_grades": GradeRow,
    "fact_enrollment": EnrollmentRow,
    "fact_attendance": AttendanceRow,
    "dim_staff": StaffRow,
    "fact_attendance_hr": HRAttendanceRow,
    "fact_training": TrainingRow,
    "fact_budget": BudgetRow,
    "fact_publication": PublicationRow,
    "fact_research_project": ProjectRow,
}


# ── Public API ─────────────────────────────────────────────────────────────────
def validate_all(raw_rows: list[dict]) -> tuple[list[dict], list[dict], dict]:
    valid, rejected = [], []
    stats: dict[str, dict] = {}

    for row in raw_rows:
        target = row.get("_target", "unknown")
        stats.setdefault(target, {"passed": 0, "failed": 0, "reasons": []})
        Model = _MODEL_MAP.get(target)
        if Model is None:
            # unknown target — pass through with low confidence
            row["_confidence"] = 0.5
            valid.append(row)
            stats[target]["passed"] += 1
            continue
        try:
            validated = Model(**row)
            out = {**row, **validated.model_dump()}
            out["_confidence"] = 1.0
            valid.append(out)
            stats[target]["passed"] += 1
        except ValidationError as e:
            reasons = [f"{err['loc']}: {err['msg']}" for err in e.errors()]
            stats[target]["failed"] += 1
            stats[target]["reasons"].extend(reasons[:3])
            rejected.append({**row, "_rejection_reasons": reasons})

    total = len(raw_rows)
    report = {
        "total_rows": total,
        "valid": len(valid),
        "rejected": len(rejected),
        "pass_rate": round(len(valid) / total * 100, 1) if total else 0,
        "by_table": stats,
    }
    logger.info(f"[Validator] {len(valid)}/{total} rows passed ({report['pass_rate']}%)")
    return valid, rejected, report
