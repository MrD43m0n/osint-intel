import uuid
import logging

from app.utils.time_utils import utcnow
from typing import Optional
from sqlalchemy.orm import Session

from app.models.c2_graph import Entity, EntityMention, RelationshipEdge
from app.models.cop import Incident

logger = logging.getLogger(__name__)

ENTITY_CATEGORIES = {
    "location": ["GPE", "LOC"],
    "person": ["PERSON"],
    "organization": ["ORG"],
    "infrastructure": ["FAC", "infrastructure"],
    "event_type": ["EVENT"],
}

def normalize_entity_name(name: str) -> str:
    return name.strip().lower()

def upsert_entity(db: Session, entity_type: str, name: str, category: str, metadata: Optional[dict] = None) -> Entity:
    normalized = normalize_entity_name(name)
    entity = db.query(Entity).filter(
        Entity.normalized_name == normalized,
        Entity.entity_type == entity_type,
    ).first()

    if entity:
        entity.mention_count += 1
        entity.last_seen_at = utcnow()
        if metadata:
            current = entity.metadata_json or {}
            current.update(metadata)
            entity.metadata_json = current
    else:
        entity = Entity(
            id=uuid.uuid4(),
            entity_type=entity_type,
            name=name,
            normalized_name=normalized,
            category=category,
            metadata_json=metadata or {},
            mention_count=1,
            first_seen_at=utcnow(),
            last_seen_at=utcnow(),
        )
        db.add(entity)

    db.flush()
    return entity

def create_entity_mention(
    db: Session,
    entity_id: uuid.UUID,
    mention_text: str,
    incident_id: Optional[uuid.UUID] = None,
    event_id: Optional[int] = None,
    source_id: Optional[uuid.UUID] = None,
    context: Optional[str] = None,
    confidence: float = 0.5,
    role: Optional[str] = None,
) -> EntityMention:
    mention = EntityMention(
        id=uuid.uuid4(),
        entity_id=entity_id,
        incident_id=incident_id,
        event_id=event_id,
        source_id=source_id,
        mention_text=mention_text,
        context=context,
        confidence=confidence,
        role=role,
    )
    db.add(mention)
    db.flush()
    return mention

def create_or_update_relationship(
    db: Session,
    source_entity_id: uuid.UUID,
    target_entity_id: uuid.UUID,
    relationship_type: str,
    strength: float = 0.5,
    context: Optional[str] = None,
) -> RelationshipEdge:
    edge = db.query(RelationshipEdge).filter(
        RelationshipEdge.source_entity_id == source_entity_id,
        RelationshipEdge.target_entity_id == target_entity_id,
        RelationshipEdge.relationship_type == relationship_type,
    ).first()

    if edge:
        edge.strength = (edge.strength + strength) / 2
        edge.mention_count += 1
        edge.last_seen_at = utcnow()
        if context:
            edge.context = context
    else:
        edge = RelationshipEdge(
            id=uuid.uuid4(),
            source_entity_id=source_entity_id,
            target_entity_id=target_entity_id,
            relationship_type=relationship_type,
            strength=strength,
            context=context,
        )
        db.add(edge)

    db.flush()
    return edge

def extract_entities_from_incident(db: Session, incident: Incident) -> list[Entity]:
    entities = []

    if incident.region:
        entity = upsert_entity(db, "region", incident.region, "location", {"type": "region"})
        create_entity_mention(db, entity.id, incident.region, incident_id=incident.id)
        entities.append(entity)

    if incident.province:
        entity = upsert_entity(db, "province", incident.province, "location", {"type": "province"})
        create_entity_mention(db, entity.id, incident.province, incident_id=incident.id)
        entities.append(entity)

    if incident.district:
        entity = upsert_entity(db, "district", incident.district, "location", {"type": "district"})
        create_entity_mention(db, entity.id, incident.district, incident_id=incident.id)
        entities.append(entity)

    if incident.incident_type:
        entity = upsert_entity(db, "incident_type", incident.incident_type.replace("_", " ").title(), "event_type")
        create_entity_mention(db, entity.id, incident.incident_type, incident_id=incident.id, confidence=0.9)
        entities.append(entity)

    if incident.source_name:
        entity = upsert_entity(db, "source", incident.source_name, "organization")
        create_entity_mention(db, entity.id, incident.source_name, incident_id=incident.id, confidence=0.8)
        entities.append(entity)

    for i in range(len(entities)):
        for j in range(i + 1, len(entities)):
            create_or_update_relationship(
                db, entities[i].id, entities[j].id,
                "associated_with", strength=0.7,
                context=f"Ambos aparecen en incidente {incident.id}",
            )

    db.flush()
    return entities

def get_entity_graph(db: Session, entity_id: Optional[uuid.UUID] = None,
                     incident_id: Optional[uuid.UUID] = None,
                     limit: int = 50) -> dict:
    query = db.query(Entity)

    if entity_id:
        query = query.filter(Entity.id == entity_id)

    entities = query.order_by(Entity.mention_count.desc()).limit(limit).all()

    entity_ids = [e.id for e in entities]
    relationships = db.query(RelationshipEdge).filter(
        RelationshipEdge.source_entity_id.in_(entity_ids),
        RelationshipEdge.target_entity_id.in_(entity_ids),
    ).order_by(RelationshipEdge.strength.desc()).limit(limit * 2).all()

    return {
        "entities": [
            {
                "id": str(e.id),
                "entity_type": e.entity_type,
                "name": e.name,
                "normalized_name": e.normalized_name,
                "category": e.category,
                "mention_count": e.mention_count,
                "first_seen_at": e.first_seen_at.isoformat() if e.first_seen_at else None,
                "last_seen_at": e.last_seen_at.isoformat() if e.last_seen_at else None,
            }
            for e in entities
        ],
        "relationships": [
            {
                "id": str(r.id),
                "source_entity_id": str(r.source_entity_id),
                "target_entity_id": str(r.target_entity_id),
                "relationship_type": r.relationship_type,
                "strength": r.strength,
                "context": r.context,
                "mention_count": r.mention_count,
            }
            for r in relationships
        ],
    }

def get_incident_graph(db: Session, incident_id: uuid.UUID) -> dict:
    mentions = db.query(EntityMention).filter(
        EntityMention.incident_id == incident_id
    ).all()

    entity_ids = list(set(m.entity_id for m in mentions))
    entities = db.query(Entity).filter(Entity.id.in_(entity_ids)).all()

    relationships = db.query(RelationshipEdge).filter(
        RelationshipEdge.source_entity_id.in_(entity_ids),
        RelationshipEdge.target_entity_id.in_(entity_ids),
    ).all()

    return {
        "entities": [
            {
                "id": str(e.id),
                "entity_type": e.entity_type,
                "name": e.name,
                "category": e.category,
                "mention_count": e.mention_count,
            }
            for e in entities
        ],
        "relationships": [
            {
                "id": str(r.id),
                "source": str(r.source_entity_id),
                "target": str(r.target_entity_id),
                "type": r.relationship_type,
                "strength": r.strength,
                "context": r.context,
            }
            for r in relationships
        ],
    }
