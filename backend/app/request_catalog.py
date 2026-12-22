"""Unit 3 data used by the catalog migration and the student profile."""

PROFILE_OPTIONS = {
    "faculty": [{"value": "engineering", "label": "Inginerie"}],
    "program": [{"value": "multimedia", "label": "Ingineria Sistemelor Multimedia"}],
    "study_cycle": [{"value": "bachelor", "label": "Licență"}, {"value": "master", "label": "Master"}],
    "field": [{"value": "systems_engineering", "label": "Ingineria sistemelor"}],
    "study_year": [{"value": value, "label": str(value)} for value in (1, 2, 3, 4)],
}


def field(key, label, kind="text", **options):
    return {"key": key, "label": label, "kind": kind, **options}


def workflow(approver=None):
    decision_role = "approver" if approver else "secretary"
    review_actions = {
        "reject": {"role": "secretary", "next": "rejected", "status": "rejected", "reason": True},
    }
    decision_actions = {
        "approve": {"role": decision_role, "next": "approved", "status": "approved"},
        "reject": {"role": decision_role, "next": "rejected", "status": "rejected", "reason": True},
    }
    if approver:
        review_actions["forward"] = {"role": "secretary", "next": "decision", "status": "review"}
    else:
        review_actions.update(decision_actions)
    steps = {
        "submitted": {"start_review": {"role": "secretary", "next": "review", "status": "review"}},
        "review": review_actions,
        "approved": {"issue": {"role": "secretary", "next": "issued", "status": "issued"}},
    }
    if approver:
        steps["decision"] = decision_actions
    return {"initial": "submitted", "approver": approver, "steps": steps}


ACADEMIC_YEAR = field("academic_year", "Anul universitar", "academic_year")
SCHOLARSHIP_DECLARATIONS = [
    field("declaration", "Declar că datele din cerere sunt corecte.", "confirmation"),
    field("consent", "Sunt de acord cu prelucrarea datelor transmise prin acest formular.", "confirmation"),
]
PHYSICAL_FIELDS = "CNP, serie și număr BI/CI, cont bancar"
SCHOLARSHIP_ATTACHMENTS = {"label": "Document justificativ"}
SCHOLARSHIP_OPTIONS = [
    {"value": "performance_ii", "label": "Bursă de performanță II"},
    {"value": "arts", "label": "Bursă specială cultural-artistică"},
    {"value": "volunteering", "label": "Bursă specială de voluntariat și activități extracurriculare"},
    {"value": "sports", "label": "Bursă de performanță sportivă"},
]

# This revision's data stays fixed. Policy changes can seed new values in a later revision.
UNIT3_CATALOG = [
    {
        "code": "certificate", "name": "Adeverință de student",
        "form_schema": {"fields": [ACADEMIC_YEAR, field("purpose", "Scopul adeverinței", "textarea")]},
        "workflow": workflow("Decan"), "rules": [],
    },
    {
        "code": "social", "name": "Bursă socială · Anexa 1",
        "form_schema": {
            "fields": [ACADEMIC_YEAR, field("state_funded", "Confirm că sunt student(ă) la buget.", "confirmation"),
                       *SCHOLARSHIP_DECLARATIONS],
            "physical_fields": PHYSICAL_FIELDS, "attachment": SCHOLARSHIP_ATTACHMENTS,
        },
        "workflow": workflow("Comisia de burse"), "rules": [],
    },
    {
        "code": "performance", "name": "Bursă · Anexa 5",
        "form_schema": {
            "fields": [ACADEMIC_YEAR, field("points", "Număr de puncte", "integer"),
                       field("scholarship_types", "Tipul bursei", "multi_select", options=SCHOLARSHIP_OPTIONS),
                       *SCHOLARSHIP_DECLARATIONS],
            "physical_fields": PHYSICAL_FIELDS, "attachment": SCHOLARSHIP_ATTACHMENTS,
        },
        "workflow": workflow("Comisia de burse"), "rules": [],
    },
    {
        "code": "reexamination", "name": "Reexaminare",
        "form_schema": {"fields": [field("exam_id", "Disciplina", "exam")]},
        "workflow": workflow(),
        "rules": [{"kind": "scheduled_exam", "id_field": "exam_id", "date_field": "exam_date"}],
    },
    {
        "code": "equivalence", "name": "Echivalare de credite",
        "form_schema": {
            "fields": [
                field("discipline", "Disciplina"), field("origin_institution", "Instituția de origine"),
                field("origin_program", "Programul de origine"),
                field("external_origin", "Proveniența disciplinei", "flag",
                      options=[{"value": True, "label": "Altă facultate sau universitate"},
                               {"value": False, "label": "Aceeași facultate"}]),
                field("credits", "Credite", "integer"), field("grade", "Nota", "decimal"),
            ],
            "attachment": {"label": "Fișa disciplinei"},
        },
        "workflow": workflow("Comisia de echivalare"),
        "rules": [{"kind": "require_attachment", "when_field": "external_origin", "equals": True}],
    },
]
