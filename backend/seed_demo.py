"""Import the local paired photos into the demo board. Only reference photos are indexed."""

import argparse
from contextlib import ExitStack
from datetime import date
from pathlib import Path
import secrets
from uuid import uuid4

import cv2
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import MASKS_DIR, UPLOADS_DIR
from app.core.database import Base, engine
from app.core.security import hash_password
from app.models.entities import Category, ImageItem, ObjectItem, User
from app.services.match_service import persist_image_analysis
from app.services.seed import seed_reference_data
from vision.pipeline import analyze_image, decode_image_bytes


DEMO_EMAIL = "board-demo@lost-found.invalid"
DEMO_NAME = "Objets de démonstration"

# Reference, category, category label, listing title. The second view stays outside the board.
LISTINGS = [
    ("1.jpeg", "carnet", "Carnet", "Carnet à spirale jaune, noir et blanc"),
    ("charge1.jpeg", "chargeur", "Chargeur", "Chargeur secteur Samsung noir"),
    ("glasses1.jpeg", "lunettes", "Lunettes", "Lunettes à monture translucide"),
    ("keys1.jpeg", "cles", "Clés", "Trousseau avec porte-clés noir"),
    ("laptop1.jpeg", "ordinateur", "Ordinateur portable", "Ordinateur noir avec autocollants"),
    ("lighter1.jpeg", "briquet", "Briquet", "Briquet vert transparent"),
    ("liziyat1.jpeg", "ecouteurs", "Écouteurs", "Écouteurs filaires blancs"),
    ("mouse1.jpeg", "souris", "Souris", "Souris noire avec logo lumineux"),
    ("phone1.jpeg", "telephone", "Téléphone", "Téléphone noir à trois objectifs"),
    ("wallet1.jpeg", "portefeuille", "Portefeuille", "Portefeuille gris et noir à carreaux"),
    ("wallet2_1.jpeg", "portefeuille", "Portefeuille", "Portefeuille noir à rabat vertical"),
    ("watch1.jpeg", "montre", "Montre", "Montre à cadran ajouré et bracelet bicolore"),
    ("watch2_1.jpeg", "montre", "Montre", "Montre argentée à cadran blanc"),
]

# Manually outlined references in the preview's 450 x 800 coordinate system.
# These annotations are for the demo gallery only, never for queries or evaluation.
BOXES = {"1.jpeg": (107, 103, 256, 366), "glasses1.jpeg": (35, 340, 380, 140)}


def seed(photos: Path) -> int:
    if engine.dialect.name != "sqlite":
        raise RuntimeError("This demo importer is for a local SQLite database only.")
    missing = [name for name, *_ in LISTINGS if not (photos / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing reference photos in {photos}: {', '.join(missing)}")

    Base.metadata.create_all(engine)
    added = 0
    with ExitStack() as cleanup:
        # The application's persistence helpers call commit(). Keep their writes in one
        # outer transaction so a failed image cannot leave a partial board.
        with engine.begin() as conn, Session(bind=conn, join_transaction_mode="rollback_only") as db:
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            seed_reference_data(db)
            owner = db.scalar(select(User).where(User.email == DEMO_EMAIL))
            if owner is None:
                owner = User(email=DEMO_EMAIL, full_name=DEMO_NAME,
                             password_hash=hash_password(secrets.token_urlsafe(32)))
                db.add(owner)
                db.flush()
            elif owner.full_name != DEMO_NAME or owner.is_admin:
                raise RuntimeError("The demo address is already in use by a different account.")

            existing = set(db.scalars(select(ObjectItem.title).where(ObjectItem.owner_id == owner.id)))
            categories = {cat.slug: cat for cat in db.scalars(select(Category))}
            for name, slug, label, title in LISTINGS:
                if title in existing:
                    continue
                img = decode_image_bytes((photos / name).read_bytes())
                box = BOXES.get(name)
                analysis = analyze_image(img, method="MANUAL" if box else "AUTO", bbox=box)
                if analysis["localization"]["bbox"] is None:
                    raise ValueError(f"No object localized in {name}")
                if slug not in categories:
                    categories[slug] = Category(slug=slug, name=label, family=slug)
                    db.add(categories[slug])
                item = ObjectItem(
                    owner_id=owner.id, type="found", status="open", title=title,
                    category=categories[slug], event_date=date.today(),
                    description="Objet de démonstration pour la recherche par photo.",
                    verification_question="Quel détail permet de reconnaître votre objet ?",
                )
                db.add(item)
                db.flush()
                dest = UPLOADS_DIR / f"demo_{item.id}_{uuid4().hex[:12]}.jpg"
                # Follow the upload route's JPEG storage convention without copying EXIF.
                ok, encoded = cv2.imencode(".jpg", img)
                if not ok:
                    raise ValueError(f"Could not encode {name}")
                with dest.open("xb") as output:
                    cleanup.callback(dest.unlink, missing_ok=True)
                    output.write(encoded.tobytes())
                row = ImageItem(object_id=item.id, file_path=str(dest))
                db.add(row)
                db.flush()
                detected = persist_image_analysis(db, row, img, analysis)
                mask = MASKS_DIR / detected.mask_path
                cleanup.callback(mask.unlink, missing_ok=True)
                if not mask.is_file():
                    raise OSError(f"Could not save mask for {name}")
                added += 1
        cleanup.pop_all()
    return added


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--photos-dir", type=Path,
                        default=Path(__file__).resolve().parents[1] / "Photos/Found")
    count = seed(parser.parse_args().photos_dir)
    print(f"Found board: {count} added, {len(LISTINGS) - count} already present.")
