#!/usr/bin/env python3
"""Update events table to add lat/lng coordinates based on location."""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.models.event import Event
from app.utils.coords import LOCATION_COORDS

def main():
    db = SessionLocal()
    try:
        events = db.query(Event).all()
        print(f"Processing {len(events)} events...")
        
        updated = 0
        for event in events:
            if event.lat and event.lng:
                continue
                
            location = (event.location or "Lima").strip()
            
            # Try exact match first
            coords = LOCATION_COORDS.get(location)
            
            # If not found, try partial match
            if not coords:
                for key in LOCATION_COORDS:
                    if key.lower() in location.lower() or location.lower() in key.lower():
                        coords = LOCATION_COORDS[key]
                        break
            
            # Default to Lima
            if not coords:
                coords = LOCATION_COORDS["Lima"]
            
            # Update event with coordinates
            event.lat = coords[0]
            event.lng = coords[1]
            updated += 1
            
            if updated % 20 == 0:
                print(f"  Updated {updated} events...")
        
        print("Committing to database...")
        db.commit()
        print(f"\nSuccessfully updated {updated} events with coordinates.")
        
        # Verify
        with_coords = db.query(Event).filter(Event.lat.isnot(None)).count()
        print(f"Events with coordinates: {with_coords}")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

if __name__ == "__main__":
    main()
