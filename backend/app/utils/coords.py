from typing import Optional, Tuple

from app.utils.text_cleaner import normalize_for_match

LOCATION_COORDS: dict[str, tuple[float, float]] = {
    "Lima": (-12.0464, -77.0428),
    "Callao": (-12.0500, -77.1167),
    "Cusco": (-13.5320, -71.9675),
    "Arequipa": (-16.4090, -71.5375),
    "La Libertad": (-8.1090, -79.0215),
    "Piura": (-5.1945, -80.6328),
    "Lambayeque": (-6.7716, -79.8409),
    "Ica": (-14.0680, -75.7312),
    "Junín": (-12.0650, -75.2049),
    "Puno": (-15.8402, -70.0219),
    "Ayacucho": (-13.1588, -74.2232),
    "Huánuco": (-9.9207, -76.2417),
    "Tacna": (-18.0146, -70.2536),
    "Moquegua": (-17.1970, -70.9350),
    "Loreto": (-3.7491, -73.2538),
    "Madre de Dios": (-12.5907, -69.1871),
    "Ucayali": (-8.3791, -74.5539),
    "Áncash": (-9.5278, -77.5281),
    "Cajamarca": (-7.1643, -78.5197),
    "Trujillo": (-8.1090, -79.0215),
    "Chiclayo": (-6.7716, -79.8409),
    "Huancayo": (-12.0650, -75.2049),
    "Iquitos": (-3.7491, -73.2538),
    "Puerto Maldonado": (-12.5907, -69.1871),
    "Pucallpa": (-8.3791, -74.5539),
    "Chimbote": (-9.0745, -78.5936),
    "Huaraz": (-9.5278, -77.5281),
    "San Juan de Miraflores": (-12.1556, -76.9667),
    "Villa El Salvador": (-12.1681, -76.9511),
    "Ate": (-12.0333, -76.9333),
    "Comas": (-11.9972, -77.0533),
    "San Borja": (-12.1069, -76.9981),
    "Surco": (-12.1375, -76.9775),
    "La Molina": (-12.0794, -76.9358),
    "Villa Maria del Triunfo": (-12.1575, -76.9403),
    "Los Olivos": (-11.9767, -77.0533),
    "Independencia": (-11.9986, -77.0581),
    "San Martin de Porres": (-12.0167, -77.0633),
    "Rímac": (-12.0367, -77.0458),
    "Breña": (-12.0489, -77.0458),
    "Pueblo Libre": (-12.0753, -77.0653),
    "Jesus Maria": (-12.0703, -77.0458),
    "Lince": (-12.0875, -77.0467),
    "Magdalena": (-12.0917, -77.0622),
    "La Victoria": (-12.0583, -77.0367),
}

# Las tablas de distritos no usan siempre las mismas tildes y mayúsculas que LOCATION_COORDS.
_COORDS_BY_NAME = {normalize_for_match(name): coords for name, coords in LOCATION_COORDS.items()}


def resolve_coords(
    region: Optional[str] = None,
    district: Optional[str] = None,
    location: Optional[str] = None,
) -> Tuple[Optional[float], Optional[float]]:
    for name in [district, region, location]:
        coords = _COORDS_BY_NAME.get(normalize_for_match(name)) if name else None
        if coords:
            return coords
    return (None, None)
