"""Candidate filtering rules to avoid unnecessary comparisons."""

from __future__ import annotations

from datetime import date, timedelta

# Tight, deliberate category families: only true visual look-alike categories share a family
CATEGORY_FAMILIES: dict[str, str] = {
    "sac_a_dos": "sac",
    "sac_de_sport": "sac",
    "sac_a_main": "sac",
    "sac": "sac",
    "telephone": "telephone",
    "tablette": "telephone",
    "portefeuille": "papiers",
    "carte_etudiant": "papiers",
    "papiers": "papiers",
    "cles": "cles",
    "bouteille": "contenant",
    "gourde": "contenant",
    "chargeur": "chargeur",
    "souris": "souris",
    "ordinateur": "ordinateur",
    "ecouteurs": "ecouteurs",
    "lunettes": "lunettes",
    "montre": "montre",
    "briquet": "briquet",
}


def same_category_family(cat_a: str, cat_b: str) -> bool:
    if not cat_a or not cat_b:
        return True
    fam_a = CATEGORY_FAMILIES.get(cat_a.lower(), cat_a.lower())
    fam_b = CATEGORY_FAMILIES.get(cat_b.lower(), cat_b.lower())
    return fam_a == fam_b


def date_compatible(lost_date: date | None, found_date: date | None, tolerance_days: int = 1) -> bool:
    """Reject found items dated strictly before lost_date minus tolerance."""
    if lost_date is None or found_date is None:
        return True
    return found_date >= (lost_date - timedelta(days=tolerance_days))


def is_valid_candidate(source: dict, candidate: dict, tolerance_days: int = 1) -> bool:
    """Apply hard business filters: opposite type, open status, category family, date."""
    if source.get("type") == candidate.get("type"):
        return False
    if candidate.get("status", "open") != "open":
        return False
    if not same_category_family(source.get("category_slug", ""), candidate.get("category_slug", "")):
        return False

    if source.get("type") == "lost":
        return date_compatible(source.get("event_date"), candidate.get("event_date"), tolerance_days)
    return date_compatible(candidate.get("event_date"), source.get("event_date"), tolerance_days)
