#!/usr/bin/env python3
"""
Script to insert 100 dummy events into the database for dashboard testing.
Focus on Lima districts (60%) and other Peru locations (40%).
"""
import sys
import os
import random
from datetime import timedelta
from app.utils.time_utils import utcnow

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal, engine
from app.models.event import Event
from app.models.raw_item import RawItem

# Lima districts (high concentration)
LIMA_DISTRICTS = [
    "Lima", "San Juan de Miraflores", "Villa El Salvador", "Callao",
    "Ate", "Comas", "San Borja", "Surco", "La Molina",
    "Villa Maria del Triunfo", "Los Olivos", "Independencia",
    "San Martin de Porres", "Rimac", "La Victoria", "Breña",
    "Pueblo Libre", "Jesus Maria", "Lince", "Magdalena"
]

# Other major cities in Peru
OTHER_CITIES = [
    "Arequipa", "Cusco", "Trujillo", "Piura", "Chiclayo",
    "Ica", "Huancayo", "Puno", "Ayacucho", "Cajamarca",
    "Tacna", "Moquegua", "Iquitos", "Chimbote", "Huaraz"
]

# Event types with weights
EVENT_TYPES = {
    "social_event": 0.4,      # Protests, strikes
    "security": 0.3,          # Crime, violence
    "natural_disaster": 0.1,  # Earthquakes, floods
    "organizational_event": 0.1, # Business events
    "general": 0.1
}

# Coordinates for Peru locations (approximate)
LOCATION_COORDS = {
    # Lima districts
    "Lima": (-12.0464, -77.0428),
    "San Juan de Miraflores": (-12.1556, -76.9667),
    "Villa El Salvador": (-12.1681, -76.9511),
    "Callao": (-12.0566, -77.1186),
    "Ate": (-12.0333, -76.9333),
    "Comas": (-11.9972, -77.0533),
    "San Borja": (-12.1069, -76.9981),
    "Surco": (-12.1375, -76.9775),
    "La Molina": (-12.0794, -76.9358),
    "Villa Maria del Triunfo": (-12.1575, -76.9403),
    "Los Olivos": (-11.9767, -77.0533),
    "Independencia": (-11.9986, -77.0581),
    "San Martin de Porres": (-12.0167, -77.0633),
    "Rimac": (-12.0367, -77.0458),
    "La Victoria": (-12.0583, -77.0367),
    "Breña": (-12.0489, -77.0458),
    "Pueblo Libre": (-12.0753, -77.0653),
    "Jesus Maria": (-12.0703, -77.0458),
    "Lince": (-12.0875, -77.0467),
    "Magdalena": (-12.0917, -77.0622),
    # Other cities
    "Arequipa": (-16.4090, -71.5375),
    "Cusco": (-13.5320, -71.9675),
    "Trujillo": (-8.1150, -79.0400),
    "Piura": (-5.1945, -80.6328),
    "Chiclayo": (-6.7714, -79.8409),
    "Ica": (-14.0678, -75.7286),
    "Huancayo": (-12.0651, -75.2049),
    "Puno": (-15.8403, -70.0217),
    "Ayacucho": (-13.1586, -74.2238),
    "Cajamarca": (-7.1643, -78.5197),
    "Tacna": (-18.0118, -70.2536),
    "Moquegua": (-17.1950, -70.9338),
    "Iquitos": (-3.7491, -73.2538),
    "Chimbote": (-9.0853, -78.5783),
    "Huaraz": (-9.5281, -77.5277),
    # Default to Lima center
    "default": (-12.0464, -77.0428),
}

# Templates for titles based on type
TITLE_TEMPLATES = {
    "social_event": [
        "Protesta en {location} por alza de precios",
        "Manifestación en {location} contra medidas gubernamentales",
        "Huelga de transportistas en {location}",
        "Bloqueo de carretera en {location}",
        "Marcha pacífica en {location} exigiendo servicios",
        "Disturbios en {location} durante manifestación",
        "Pobladores de {location} se movilizan por derechos",
    ],
    "security": [
        "Robo agravado en {location}",
        "Enfrentamiento en {location} deja heridos",
        "Explosión en mercado de {location}",
        "Secuestro en {location} conexiones política",
        "Extorsión a comerciantes en {location}",
        "Violencia familiar en {location} deja un fallecido",
    ],
    "natural_disaster": [
        "Inundación en {location} por lluvias intensas",
        "Terremoto de 5.2 grados sacude {location}",
        "Lluvias causan huaicos en {location}",
        "Incendio forestal en {location} amenaza viviendas",
        "Deslizamiento bloquea carretera en {location}",
    ],
    "organizational_event": [
        "Reunión de empresarios en {location} busca inversiones",
        "Conferencia sobre economía se realizará en {location}",
        "Nueva sucursal bancaria abre en {location}",
        "Fusión empresarial anunciada en {location}",
    ],
    "general": [
        "Festival cultural en {location} atrae turistas",
        "Inauguración de obra pública en {location}",
        "Nuevo alcalde asume en {location}",
        "Campaña de salud gratuita en {location}",
    ]
}

def generate_embedding():
    """Generate a random 384-dimension vector (as list of floats)."""
    return [random.uniform(-1, 1) for _ in range(384)]

def generate_event(db, index):
    """Generate a single event."""
    # Decide location: 60% Lima, 40% other
    if random.random() < 0.6:
        location = random.choice(LIMA_DISTRICTS)
    else:
        location = random.choice(OTHER_CITIES)
    
    # Choose event type based on weights
    event_type = random.choices(
        list(EVENT_TYPES.keys()),
        weights=list(EVENT_TYPES.values())
    )[0]
    
    # Generate title
    template = random.choice(TITLE_TEMPLATES[event_type])
    title = template.format(location=location)
    
    # Generate summary
    summary = f"Evento ocurrido en {location}. {title}. Detalles adicionales sobre el incidente."
    
    # Risk score based on type and location
    base_risk = {
        "security": random.uniform(0.6, 0.95),
        "natural_disaster": random.uniform(0.5, 0.9),
        "social_event": random.uniform(0.3, 0.8),
        "organizational_event": random.uniform(0.1, 0.4),
        "general": random.uniform(0.1, 0.3),
    }[event_type]
    
    # Adjust risk for Lima (higher sensitivity)
    if location in LIMA_DISTRICTS:
        base_risk = min(base_risk * 1.2, 1.0)
    
    risk_score = round(base_risk, 3)
    
    # Determine risk level
    if risk_score < 0.3:
        risk_level = "bajo"
    elif risk_score < 0.6:
        risk_level = "medio"
    elif risk_score < 0.8:
        risk_level = "alto"
    else:
        risk_level = "critico"
    
    # Mentions and diversity
    mentions_count = random.randint(1, 50)
    source_diversity = random.randint(1, 5)
    
    # Spike score
    spike_score = random.uniform(0, 1) if random.random() < 0.3 else 0.0
    is_spike = spike_score > 0.7
    
    # Timestamps: spread over last 7 days
    days_ago = random.randint(0, 7)
    hours_ago = random.randint(0, 23)
    created_at = utcnow() - timedelta(days=days_ago, hours=hours_ago)
    last_updated_at = created_at + timedelta(hours=random.randint(1, 48))
    
    # Embedding as vector string (pgvector expects a string representation)
    # We'll store as string of list; the column is vector(384) but we can insert as string
    # Actually, we need to insert as a vector literal. Let's use the format '[...]'
    embedding_list = generate_embedding()
    embedding_str = "[" + ",".join(str(x) for x in embedding_list) + "]"
    
    # Get coordinates for location
    coords = LOCATION_COORDS.get(location)
    if not coords:
        # Try partial match
        for key, value in LOCATION_COORDS.items():
            if key.lower() in location.lower() or location.lower() in key.lower():
                coords = value
                break
    if not coords:
        coords = LOCATION_COORDS["default"]
    
    return Event(
        title=title,
        type=event_type,
        summary=summary,
        location=location,
        risk_score=risk_score,
        risk_level=risk_level,
        mentions_count=mentions_count,
        source_diversity=source_diversity,
        spike_score=spike_score,
        is_spike=is_spike,
        created_at=created_at,
        last_updated_at=last_updated_at,
        embedding=embedding_str,  # This will be cast to vector type
        lat=coords[0],
        lng=coords[1],
    )

def main():
    db = SessionLocal()
    try:
        print("Generating 100 events...")
        events = []
        for i in range(100):
            event = generate_event(db, i)
            db.add(event)
            events.append(event)
            if (i+1) % 20 == 0:
                print(f"  Generated {i+1} events...")
        
        print("Committing to database...")
        db.commit()
        
        # Refresh to get IDs
        for event in events:
            db.refresh(event)
        
        print(f"Successfully inserted {len(events)} events.")
        
        # Print some statistics
        from sqlalchemy import func
        stats = db.query(
            Event.risk_level,
            func.count(Event.id).label('count')
        ).group_by(Event.risk_level).all()
        
        print("\nEvents by risk level:")
        for level, count in stats:
            print(f"  {level}: {count}")
        
        stats2 = db.query(
            Event.location,
            func.count(Event.id).label('count')
        ).group_by(Event.location).order_by(func.count(Event.id).desc()).limit(10).all()
        
        print("\nTop 10 locations:")
        for loc, cnt in stats2:
            print(f"  {loc}: {cnt}")
    
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
