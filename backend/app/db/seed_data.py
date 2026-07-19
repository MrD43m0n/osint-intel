import logging
from app.core.database import SessionLocal
from app.models.event import Event

logger = logging.getLogger(__name__)


def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(Event).count() > 0:
            logger.info("Data already seeded.")
            return

        logger.info("Seeding demo data...")

        events = [
            Event(
                title="Protesta en Villa El Salvador",
                type="social_event",
                summary="Ciudadanos bloquean avenida en protesta por alza de precios",
                location="lima",
                risk_score=0.65,
                risk_level="medio",
                mentions_count=15,
                source_diversity=3,
            ),
            Event(
                title="Inundación en Arequipa",
                type="natural_disaster",
                summary="Lluvias intensas causan inundaciones en zona norte",
                location="arequipa",
                risk_score=0.85,
                risk_level="critico",
                mentions_count=28,
                source_diversity=4,
            ),
        ]

        for event in events:
            db.add(event)

        db.commit()
        logger.info("Seeded %s demo events.", len(events))

    except Exception as e:
        logger.error("Error seeding data: %s", e)
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
