import math
import re
import unicodedata

from geometria import obal

STRANY = ["top", "bottom", "front", "back", "left", "right"]
POZICIE = [
    "center", "front", "back", "left", "right", "top", "bottom",
    "front_left", "front_right", "back_left", "back_right",
    "top_left", "top_right", "bottom_left", "bottom_right",
    "top_front", "top_back", "bottom_front", "bottom_back",
]
ORIENTACIE = {
    "up": [0.0, 0.0, 0.0],
    "down": [math.pi, 0.0, 0.0],
    "front": [math.pi / 2, 0.0, 0.0],
    "back": [-math.pi / 2, 0.0, 0.0],
    "right": [0.0, math.pi / 2, 0.0],
    "left": [0.0, -math.pi / 2, 0.0],
}
PODLAHA = {"floor", "podlaha", "zem", "ground", ""}
PRIMITIVA = {"cube", "cylinder", "sphere", "cone"}

NORMALA = {"top": (2, 1), "bottom": (2, -1), "back": (1, 1), "front": (1, -1), "right": (0, 1), "left": (0, -1)}
SLOVO_OS = NORMALA  
NA_GULI = 0.45  
ZANORENIE = 0.25  


def normalizuj(text):
    text = unicodedata.normalize("NFKD", str(text))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _cisla(hodnoty, n=3):
    return isinstance(hodnoty, list) and len(hodnoty) == n and all(isinstance(v, (int, float)) for v in hodnoty)


def _over_cast(cast, i):
    """Skontroluje jednu cast relativneho popisu. Vrati zoznam chyb (prazdny = OK)."""
    meno = cast.get("name", f"#{i}") if isinstance(cast, dict) else f"#{i}"
    if not isinstance(cast, dict):
        return [f"Part {i} is not an object."]
    chyby = []
    if not cast.get("name"):
        chyby.append(f"Part {i} has no name.")
    if cast.get("primitive") not in PRIMITIVA:
        chyby.append(f"Part '{meno}': primitive must be one of {sorted(PRIMITIVA)}.")
    if not _cisla(cast.get("dimensions")) or any(v <= 0 for v in cast["dimensions"]):
        chyby.append(f"Part '{meno}': dimensions must be 3 positive numbers [width, depth, height].")
    if cast.get("side", "top") not in STRANY:
        chyby.append(f"Part '{meno}': side must be one of {STRANY}.")
    if cast.get("position", "center") not in POZICIE:
        chyby.append(f"Part '{meno}': unknown position '{cast.get('position')}'.")
    if cast.get("orientation", "up") not in ORIENTACIE:
        chyby.append(f"Part '{meno}': orientation must be one of {list(ORIENTACIE)}.")
    if "offset" in cast and not _cisla(cast["offset"]):
        chyby.append(f"Part '{meno}': offset must be 3 numbers.")
    return chyby


def _umiestni(cast, rodic):
    """Vypocita location casti. rodic = None (podlaha) alebo (minimum, maximum, primitive)."""
    rot = ORIENTACIE[cast.get("orientation", "up")]
    dims = cast["dimensions"]
    lo, hi = obal({"location": [0, 0, 0], "dimensions": dims, "rotation_euler": rot})
    loc = [0.0, 0.0, 0.0]

    if rodic is None:
        loc[2] = -lo[2]  
    else:
        pmin, pmax, pprim = rodic
        stred = [(pmin[k] + pmax[k]) / 2 for k in range(3)]
        polos = [(pmax[k] - pmin[k]) / 2 for k in range(3)]
        os_n, smer = NORMALA[cast.get("side", "top")]
        gula = pprim == "sphere"

        for k in range(3):
            loc[k] = stred[k] - (lo[k] + hi[k]) / 2

        for slovo in cast.get("position", "center").split("_"):
            if slovo == "center" or slovo not in SLOVO_OS:
                continue
            k, s = SLOVO_OS[slovo]
            if k == os_n:
                continue  
            if gula:
                loc[k] = stred[k] + s * NA_GULI * polos[k]
            elif s < 0:
                loc[k] = pmin[k] - lo[k]
            else:
                loc[k] = pmax[k] - hi[k]

        if gula:
            suma = sum(((loc[k] - stred[k]) / polos[k]) ** 2 for k in range(3) if k != os_n and polos[k] > 0)
            vyska = polos[os_n] * math.sqrt(max(0.0, 1 - suma))
            hlbka = hi[os_n] - lo[os_n]
            povrch = stred[os_n] + smer * (vyska - ZANORENIE * hlbka)
        else:
            povrch = pmax[os_n] if smer > 0 else pmin[os_n]
        loc[os_n] = povrch - lo[os_n] if smer > 0 else povrch - hi[os_n]

    for k, d in enumerate(cast.get("offset", [0, 0, 0])):
        loc[k] += d
    return [round(v, 4) for v in loc], rot


HORIZONTALNE = ("front", "back", "left", "right")


def _roh(slova):
    predozadu = [s for s in ("front", "back") if s in slova]
    bok = [s for s in ("left", "right") if s in slova]
    return "_".join(predozadu[:1] + bok[:1]) or "center"


def preusporiadaj(popis):
    """Rozpozna vzor 'nohy na podlahe, doska navrchu jednej nohy' a prevedie ho
    na 'doska na podlahe, nohy zospodu dosky'. Vrati zoznam vykonanych uprav."""
    casti = [c for c in popis.get("parts", []) if isinstance(c, dict) and c.get("name")]
    na_podlahe = [c for c in casti if normalizuj(c.get("attach_to", "floor")) in PODLAHA]
    if len(na_podlahe) < 2:
        return []
    mena_podlahy = {normalizuj(c["name"]) for c in na_podlahe}
    kandidati = [c for c in casti
                 if normalizuj(c.get("attach_to", "")) in mena_podlahy and c.get("side") == "top"
                 and _cisla(c.get("dimensions"))]
    if not kandidati:
        return []
    hlavna = max(kandidati, key=lambda c: c["dimensions"][0] * c["dimensions"][1]) 

    upravy = [f"'{hlavna['name']}' je hlavná časť (na podlahe), časti z podlahy sú pripevnené zospodu k nej."]
    hlavna.update({"attach_to": "floor", "side": "top", "position": "center"})
    for cast in na_podlahe:
        slova = set(str(cast.get("position", "")).split("_")) | {cast.get("side", "")}
        cast.update({"attach_to": hlavna["name"], "side": "bottom",
                     "position": _roh(slova & set(HORIZONTALNE))})
    return upravy


def _skontroluj_nohy(casti_rel, umiestnene):
    """Casti pripevnene zospodu k tej istej casti musia koncit v rovnakej vyske (inak sa objekt kyva)."""
    chyby = []
    skupiny = {}
    for c in casti_rel:
        noha = c["dimensions"][2] > max(c["dimensions"][0], c["dimensions"][1]) 
        if c.get("side") == "bottom" and noha and normalizuj(c["name"]) in umiestnene:
            skupiny.setdefault(normalizuj(c.get("attach_to", "")), []).append(c)
    for rodic, deti in skupiny.items():
        if len(deti) < 2:
            continue
        spodky = {c["name"]: umiestnene[normalizuj(c["name"])][0][2] for c in deti}
        if max(spodky.values()) - min(spodky.values()) > 0.01:
            popis = ", ".join(f"'{m}' height {c['dimensions'][2]:.2f}" for m, c in zip(spodky, deti))
            chyby.append(f"The legs under '{deti[0]['attach_to']}' have different lengths ({popis}), "
                         f"the object would not stand level. Give them the same height (dimensions[2]).")
    return chyby


def poskladaj(popis):
    """Z relativneho popisu urobi absolutny (location, dimensions, rotation_euler).

    Vrati (absolutny_popis, chyby, upravy). Chybne casti sa vynechaju a ich chyby sa vratia.
    """
    if not isinstance(popis, dict) or not isinstance(popis.get("parts"), list) or not popis["parts"]:
        return {"parts": []}, ["The JSON must contain a non-empty 'parts' list."], []

    import copy
    popis = copy.deepcopy(popis) 
    upravy = preusporiadaj(popis)
    chyby = []
    platne = []
    mena = {}
    for i, cast in enumerate(popis["parts"]):
        problemy = _over_cast(cast, i)
        if problemy:
            chyby += problemy
            continue
        kluc = normalizuj(cast["name"])
        if kluc in mena:
            chyby.append(f"The name '{cast['name']}' is used more than once, every part needs a different name.")
            continue
        mena[kluc] = cast
        platne.append(cast)

    umiestnene = {} 
    vysledok = []
    zostava = list(platne)
    while zostava:
        pokrok = False
        for cast in list(zostava):
            rodic_meno = normalizuj(cast.get("attach_to", "floor"))
            if rodic_meno in PODLAHA:
                rodic = None
            elif rodic_meno in umiestnene:
                rodic = umiestnene[rodic_meno]
            else:
                continue 
            loc, rot = _umiestni(cast, rodic)
            absolutna = {
                "name": cast["name"],
                "primitive": cast["primitive"],
                "location": loc,
                "dimensions": cast["dimensions"],
                "rotation_euler": [round(r, 4) for r in rot],
                "color": cast.get("color", [0.7, 0.7, 0.7]) if _cisla(cast.get("color")) else [0.7, 0.7, 0.7],
            }
            mn, mx = obal(absolutna)
            umiestnene[normalizuj(cast["name"])] = (mn, mx, cast["primitive"])
            vysledok.append(absolutna)
            zostava.remove(cast)
            pokrok = True
        if not pokrok:
            for cast in zostava:
                chyby.append(
                    f"Part '{cast['name']}' is attached to '{cast.get('attach_to')}', "
                    f"but no such part exists. Use the name of another part or 'floor'."
                )
            break

    chyby += _skontroluj_nohy(platne, umiestnene)
    return {"object_name": popis.get("object_name", "objekt"), "parts": vysledok}, chyby, upravy
