"""Database seed for default categories and campus zones."""

from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.entities import Category, Zone

DEFAULT_CATEGORIES = [
    ("sac_a_dos", "Sac à dos", "sac"),
    ("sac_de_sport", "Sac de sport", "sac"),
    ("telephone", "Téléphone", "electronique"),
    ("portefeuille", "Portefeuille", "papiers"),
    ("carte_etudiant", "Carte d'étudiant", "papiers"),
    ("cles", "Clés", "cles"),
    ("bouteille", "Bouteille / Gourde", "contenant"),
]

DEFAULT_ZONES = [
    ("bibliotheque", "Bibliothèque"),
    ("amphi_a", "Amphithéâtre A"),
    ("amphi_b", "Amphithéâtre B"),
    ("cafeteria", "Cafétéria"),
    ("hall", "Hall principal"),
    ("parking", "Parking"),
    ("laboratoire", "Laboratoires"),
]


def seed_reference_data(db: Session) -> None:
    if db.query(Category).count() == 0:
        for slug, name, family in DEFAULT_CATEGORIES:
            db.add(Category(slug=slug, name=name, family=family))
    if db.query(Zone).count() == 0:
        for slug, name in DEFAULT_ZONES:
            db.add(Zone(slug=slug, name=name))
    db.commit()
