"""Build an offline, self-contained 3D preview from the engine's floor geometry."""
import json
from pathlib import Path

def model(floors):
    keys = ("court","name","W","D","rooms","cells","doors","windows","furniture")
    data=[{key:f[key] for key in keys} for f in floors]
    return with_stairs(data)

def with_stairs(floors):
    from stairways import TYPES,geometry
    floors=[dict(f) for f in floors]
    for f in floors:
        r=next((r for r in f["rooms"] if r["type"]=="stairs"),None)
        if r:
            f["flights"]={k:geometry(r,k) for k in TYPES}
    return floors

def viewer(floors):
    floors=with_stairs(floors)
    read = lambda name: Path(__file__).with_name(name).read_text(encoding="utf8")
    return (read("viewer.html").replace("<!--MEP-->",read("mep.html")).replace("/*SERVICES*/",read("mep.js")).replace("/*INTERIORS*/",read("interiors.js")).replace("/*LIB*/", read("three.min.js"))
            .replace("/*DATA*/", json.dumps(floors).replace("<",r"\u003c")))
