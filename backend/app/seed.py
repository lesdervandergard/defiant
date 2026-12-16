"""Synthetic demo data. No real patient information is ever used."""
import os
import random
import secrets
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import MedicalRecord, Patient, Priority, RecordCategory, Role, User
from app.services.core import create_user

FIRST = ["Ava", "Liam", "Noah", "Emma", "Olivia", "Mia", "Lucas", "Zoe", "Ethan", "Nora",
         "Amir", "Priya", "Chen", "Sofia", "Diego", "Hana", "Omar", "Lena", "Ravi", "Tara"]
LAST = ["Nguyen", "Garcia", "Patel", "Kim", "Okafor", "Silva", "Novak", "Haddad",
        "Larsen", "Rossi", "Tanaka", "Murphy", "Khan", "Dubois", "Ivanov"]
TITLES = {
    RecordCategory.diagnosis: ["Hypertension", "Type 2 diabetes", "Asthma", "Migraine"],
    RecordCategory.medication: ["Lisinopril 10mg", "Metformin 500mg", "Albuterol inhaler"],
    RecordCategory.lab_result: ["CBC panel", "HbA1c", "Lipid panel", "Metabolic panel"],
    RecordCategory.visit_note: ["Annual checkup", "Follow-up visit", "Telehealth consult"],
    RecordCategory.immunization: ["Influenza vaccine", "Tdap booster", "COVID-19 booster"],
    RecordCategory.allergy: ["Penicillin allergy", "Peanut allergy"],
    RecordCategory.procedure: ["Blood draw", "ECG", "Minor wound care"],
}

DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD") or f"Aa1!{secrets.token_urlsafe(12)}"


def seed(db: Session, patients: int = 60) -> None:
    if db.query(User).count():
        return
    rng = random.Random(42)
    admin = create_user(db, "admin@example.com", "Alex Admin", DEMO_PASSWORD, Role.admin)
    provider = create_user(db, "provider@example.com", "Dr. Priya Provider", DEMO_PASSWORD, Role.provider)
    create_user(db, "provider2@example.com", "Dr. Sam Clinician", DEMO_PASSWORD, Role.provider)
    create_user(db, "user@example.com", "Una User", DEMO_PASSWORD, Role.user)
    db.flush()

    now = datetime.now(timezone.utc)
    for i in range(1, patients + 1):
        dob = date.today() - timedelta(days=rng.randint(30, 365 * 90))
        p = Patient(
            mrn=f"MRN{date.today().year}{i:06d}",
            first_name=rng.choice(FIRST),
            last_name=rng.choice(LAST),
            date_of_birth=dob,
            gender=rng.choice(["female", "male", "other", "unknown"]),
            phone=f"555-01{rng.randint(0, 99):02d}",
            email=f"patient{i}@example.com",
            address=f"{rng.randint(10, 999)} Synthetic St",
            medical_history="Synthetic demo history.",
            status=rng.choices(["active", "inactive", "discharged"], [8, 1, 1])[0],
            created_by_id=provider.id,
        )
        db.add(p)
        db.flush()
        for _ in range(rng.randint(1, 6)):
            cat = rng.choice(list(RecordCategory))
            db.add(
                MedicalRecord(
                    patient_id=p.id,
                    category=cat,
                    priority=rng.choices(list(Priority), [8, 3, 1])[0],
                    title=rng.choice(TITLES[cat]),
                    content="Synthetic record content for demonstration.",
                    author_id=provider.id,
                    created_at=now - timedelta(days=rng.randint(0, 170)),
                )
            )
    db.commit()
