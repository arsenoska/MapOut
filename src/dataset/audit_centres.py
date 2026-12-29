"""Reference points for screening only. Never use as visitor entrances.

The original eight approximate geocoding centres are preserved.
Additional settlement nodes © OpenStreetMap contributors, ODbL 1.0.
https://www.openstreetmap.org/copyright
https://download.geofabrik.de/europe/macedonia/macedonia-261227.osm.pbf
Source links use https://www.openstreetmap.org/node/{id}.
Dojran uses Star Dojran. Negotino uses the town in the Tikveš area.
"""

from src.routing.geocoding import DESTINATION_CENTERS

# Latitude, longitude, OSM node ID
SETTLEMENTS = {
    "Berovo": (41.706668, 22.8535559, 417729806),
    "Debar": (41.523466, 20.5269779, 293595929),
    "Delčevo": (41.9668344, 22.7767722, 417730489),
    "Demir Hisar": (41.2239873, 21.2034144, 305729836),
    "Dojran": (41.1827308, 22.7215952, 367783095),
    "Gevgelija": (41.1388664, 22.5033192, 155946734),
    "Gradsko": (41.5767739, 21.945859, 5001556395),
    "Kavadarci": (41.4332802, 22.0122593, 365758611),
    "Kičevo": (41.5089037, 20.9585155, 299302852),
    "Konče": (41.4956527, 22.3854735, 1993613357),
    "Kočani": (41.9211332, 22.4114182, 417839656),
    "Kratovo": (42.079261, 22.1802182, 418344961),
    "Kriva Palanka": (42.2038104, 22.3336663, 371046217),
    "Kumanovo": (42.135913, 21.7185474, 371046021),
    "Makedonska Kamenica": (42.0212441, 22.588668, 417850747),
    "Makedonski Brod": (41.507489, 21.2165416, 391281623),
    "Negotino": (41.4844229, 22.0905903, 386785913),
    "Pehčevo": (41.7635729, 22.8873017, 6228439417),
    "Prilep": (41.3444984, 21.5527115, 388170933),
    "Radoviš": (41.639832, 22.4645893, 1879675180),
    "Resen": (41.0900531, 21.0130599, 11722011055),
    "Staro Nagoričane": (42.1990188, 21.8294161, 1879636653),
    "Strumica": (41.4390081, 22.6374139, 185561545),
    "Veles": (41.718869, 21.7705695, 324836987),
    "Vinica": (41.8847356, 22.5044468, 418352424),
    "Čaška": (41.6472279, 21.6913009, 414722745),
    "Štip": (41.7374724, 22.1935856, 417840346),
}

AUDIT_CENTRES = {
    **{city: (lat, lon) for city, (lat, lon, _) in SETTLEMENTS.items()},
    **DESTINATION_CENTERS,
}
