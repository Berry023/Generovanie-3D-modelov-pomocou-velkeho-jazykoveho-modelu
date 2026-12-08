import argparse
import copy
import json
import re
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

from geometria import posun_na_podlahu, skontroluj_geometriu
from skladanie import ORIENTACIE, POZICIE, STRANY, poskladaj


POVOLENE_PRIMITIVA = {"cube", "cylinder", "sphere", "cone"}
DEFAULT_MODEL_TEXT = "qwen2.5:7b"        
DEFAULT_MODEL_KOD = "qwen2.5-coder:7b"  
POCET_NAVRHOV = 3 
MAX_OPRAV = 2   
KONTEXT = 8192         

SCHEMA = {
    "type": "object",
    "properties": {
        "object_name": {"type": "string"},
        "parts": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "primitive": {"type": "string", "enum": sorted(POVOLENE_PRIMITIVA)},
                    "dimensions": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3},
                    "attach_to": {"type": "string"},
                    "side": {"type": "string", "enum": STRANY},
                    "position": {"type": "string", "enum": POZICIE},
                    "orientation": {"type": "string", "enum": list(ORIENTACIE)},
                    "color": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3},
                },
                "required": ["name", "primitive", "dimensions", "attach_to", "side", "position", "orientation", "color"],
            },
        },
    },
    "required": ["object_name", "parts"],
}

ZAKLAD = Path(__file__).resolve().parent  
PROMPTY = ZAKLAD / "prompty"
BEHY = ZAKLAD / "behy"

def konceptualizuj(zadanie, model):
    import ollama
    system_prompt = (PROMPTY / "setup_prompt_1.txt").read_text(encoding="utf-8")
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": zadanie},
        ],
        options={"temperature": 0.5},
    )
    rozsireny_popis = odpoved["message"]["content"]
    return rozsireny_popis

def planuj(zadanie, model):
    import ollama
    system_prompt = (PROMPTY / "setup_prompt_2.txt").read_text(encoding="utf-8")
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": zadanie},
        ],
        options={"temperature": 0.4},
    )
    plan = odpoved["message"]["content"]
    return plan

def chat_json(model, system_prompt, vstup, teplota, seed):
    import ollama
    spravy = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": vstup},
    ]
    nastavenia = {"temperature": teplota, "seed": seed, "num_ctx": KONTEXT}
    try:
        odpoved = ollama.chat(model=model, messages=spravy, format=SCHEMA, options=nastavenia)
    except ollama.ResponseError:
        odpoved = ollama.chat(model=model, messages=spravy, format="json", options=nastavenia)
    return parsuj_json(odpoved["message"]["content"])


def modeluj(zadanie, plan, model, teplota=0.3, seed=1):
    system_prompt = (PROMPTY / "setup_prompt_3.txt").read_text(encoding="utf-8")
    vstup = f"Task: {zadanie}\n\nParts plan:\n{plan}"
    return chat_json(model, system_prompt, vstup, teplota, seed)

def skontroluj(zadanie, popis, model):
    import ollama
    system_prompt = (PROMPTY / "check_prompt.txt").read_text(encoding="utf-8")
    vstup = (
        f"Zadanie: {zadanie}\n\n"
        f"JSON popis objektu:\n"
        f"{json.dumps(popis, indent=2, ensure_ascii=False)}"
    )
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": vstup},
        ],
        options={"temperature": 0.2},
    )
    return odpoved["message"]["content"]


def oprav(zadanie, plan, predchadzajuci_popis, kritika, model, seed=100):
    system_prompt = (PROMPTY / "setup_prompt_3.txt").read_text(encoding="utf-8")
    vstup = (
        f"Task: {zadanie}\n\n"
        f"Parts plan:\n{plan}\n\n"
        f"Previous JSON attempt:\n"
        f"{json.dumps(predchadzajuci_popis, indent=2, ensure_ascii=False)}\n\n"
        f"The check found these errors:\n{kritika}\n\n"
        f"Fix only these errors and keep all other parts unchanged. "
        f"Return the whole new JSON in the same format."
    )
    return chat_json(model, system_prompt, vstup, 0.3, seed)

def parsuj_json(text):
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start:end + 1])

    raise ValueError("V odpovedi LLM sa nenasiel JSON.")


def validuj(popis):
    if "parts" not in popis or not isinstance(popis["parts"], list):
        raise ValueError("Chyba pole 'parts'.")
    if len(popis["parts"]) == 0:
        raise ValueError("Objekt nema casti.")

    povinne = ["name", "primitive", "location", "dimensions"]

    for i in range(len(popis["parts"])):
        cast = popis["parts"][i]

        for pole in povinne:
            if pole not in cast:
                raise ValueError(f"Cast {i} nema pole '{pole}'.")

        if cast["primitive"] not in POVOLENE_PRIMITIVA:
            raise ValueError(f"Nezname primitivum: {cast['primitive']}")

        for vektor in ["location", "dimensions"]:
            hodnoty = cast[vektor]
            if not isinstance(hodnoty, list) or len(hodnoty) != 3:
                raise ValueError(f"Cast {i}: pole '{vektor}' musi mat 3 hodnoty.")
            if not all(isinstance(v, (int, float)) for v in hodnoty):
                raise ValueError(f"Cast {i}: pole '{vektor}' musi obsahovat cisla.")

        if any(v <= 0 for v in cast["dimensions"]):
            raise ValueError(f"Cast {i}: rozmery musia byt kladne.")


BLENDER_HEADER = '''import bpy

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()


def add_part(name, primitive, location, scale, rotation_euler, color):
    if primitive == "cube":
        bpy.ops.mesh.primitive_cube_add(location=location)
    elif primitive == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(location=location)
    elif primitive == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(location=location)
    elif primitive == "cone":
        bpy.ops.mesh.primitive_cone_add(location=location)

    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.rotation_euler = rotation_euler

    mat = bpy.data.materials.new(name=name + "_mat")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    r, g, b = color
    bsdf.inputs["Base Color"].default_value = (r, g, b, 1.0)
    obj.data.materials.append(mat)


'''

BLENDER_FOOTER = '''
bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
bpy.context.active_object.data.energy = 3.0
'''


def vytvor_blender_skript(popis):
    casti = popis["parts"]
    riadky = [BLENDER_HEADER]

    for cast in casti:
        nazov = cast["name"].replace('"', '\\"')
        prim = cast["primitive"]
        loc = tuple(cast["location"])
        scale = tuple(d / 2 for d in cast["dimensions"])
        rot = tuple(cast.get("rotation_euler", [0, 0, 0]))
        color = tuple(cast.get("color", [0.7, 0.7, 0.7]))

        volanie = (
            f'add_part(\n'
            f'    name="{nazov}",\n'
            f'    primitive="{prim}",\n'
            f'    location={loc},\n'
            f'    scale={scale},\n'
            f'    rotation_euler={rot},\n'
            f'    color={color},\n'
            f')'
        )
        riadky.append(volanie)

    riadky.append(BLENDER_FOOTER)
    return "\n".join(riadky)


def _mock_cast(name, prim, dims, to, side, pos, color):
    return {"name": name, "primitive": prim, "dimensions": dims, "attach_to": to,
            "side": side, "position": pos, "orientation": "up", "color": color}


DREVO = [0.55, 0.27, 0.07]
MOCK_ODPOVEDE = {
    "stolicka": {
        "object_name": "stolicka",
        "parts": [
            _mock_cast("sedak", "cube", [0.45, 0.45, 0.04], "floor", "top", "center", DREVO),
            _mock_cast("noha_predna_lava", "cylinder", [0.04, 0.04, 0.43], "sedak", "bottom", "front_left", DREVO),
            _mock_cast("noha_predna_prava", "cylinder", [0.04, 0.04, 0.43], "sedak", "bottom", "front_right", DREVO),
            _mock_cast("noha_zadna_lava", "cylinder", [0.04, 0.04, 0.43], "sedak", "bottom", "back_left", DREVO),
            _mock_cast("noha_zadna_prava", "cylinder", [0.04, 0.04, 0.43], "sedak", "bottom", "back_right", DREVO),
            _mock_cast("operadlo", "cube", [0.45, 0.03, 0.45], "sedak", "top", "back", DREVO),
        ],
    },
}


def nazov_behu(zadanie):
 
    text = unicodedata.normalize("NFKD", zadanie)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^A-Za-z0-9]+", "_", text).strip("_").lower()
    return text[:30] or "objekt"


def vytvor_priecinok_behu(zadanie):
    cas = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    priecinok = BEHY / f"{cas}_{nazov_behu(zadanie)}"
    cislo = 2
    while priecinok.exists():  
        priecinok = BEHY / f"{cas}_{nazov_behu(zadanie)}_{cislo}"
        cislo += 1
    priecinok.mkdir(parents=True)
    return priecinok


def uloz_text(priecinok, nazov, text):
    (priecinok / nazov).write_text(text, encoding="utf-8")


def uloz_json(priecinok, nazov, data):
    uloz_text(priecinok, nazov, json.dumps(data, indent=2, ensure_ascii=False))


def vyhodnot(popis):
    """Poskladá relativny popis a skontroluje ho. Vrati (absolutny_popis, chyby, upozornenia)."""
    absolutny, chyby, upravy = poskladaj(popis)
    upozornenia = [f"Štruktúra upravená: {u}" for u in upravy]
    if absolutny["parts"]:
        posun = posun_na_podlahu(absolutny) 
        chyby_geo, upozornenia_geo = skontroluj_geometriu(absolutny)
        upozornenia += upozornenia_geo
        chyby += chyby_geo
        if abs(posun) > 0.005:
            upozornenia.insert(0, f"Objekt bol postavený na podlahu (posun {posun:+.2f} m).")
    return absolutny, chyby, upozornenia


def text_kontroly(chyby, upozornenia):
    riadky = [f"CHYBY ({len(chyby)}):"] + [f"- {c}" for c in chyby]
    riadky += ["", f"UPOZORNENIA ({len(upozornenia)}):"] + [f"- {u}" for u in upozornenia]
    return "\n".join(riadky)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    parser.add_argument("--model-text", default=DEFAULT_MODEL_TEXT)
    parser.add_argument("--model-kod", default=DEFAULT_MODEL_KOD)
    parser.add_argument("--navrhy", type=int, default=POCET_NAVRHOV)
    parser.add_argument("--prompty", choices=["en", "sk"], default="en") 
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()

    global PROMPTY
    if args.prompty == "sk":
        PROMPTY = ZAKLAD / "prompty" / "sk"

    if args.mock and args.prompt.lower().strip() not in MOCK_ODPOVEDE:
        print(f"Mock nema '{args.prompt}'. Dostupne: {list(MOCK_ODPOVEDE.keys())}")
        sys.exit(1)

    beh = vytvor_priecinok_behu(args.prompt)
    info = {
        "zadanie": args.prompt,
        "model_text": args.model_text,
        "model_kod": args.model_kod,
        "pocet_navrhov": args.navrhy,
        "prompty": args.prompty,
        "mock": args.mock,
        "spustenie": datetime.now().isoformat(timespec="seconds"),
        "casy_s": {},
        "navrhy": [],
        "opravy": [],
    }
    start_behu = time.perf_counter()

    def zmeraj(krok, funkcia, *argumenty, **kw):
        print(f"  {krok}...")
        start = time.perf_counter()
        try:
            return funkcia(*argumenty, **kw)
        finally:
            info["casy_s"][krok] = round(time.perf_counter() - start, 1)  

    def zaznamenaj(predpona, popis, zoznam, cislo):

        uloz_json(beh, f"{predpona}.json", popis)
        absolutny, chyby, upozornenia = vyhodnot(popis)
        uloz_text(beh, f"{predpona}_kontrola.txt", text_kontroly(chyby, upozornenia))
        zoznam.append({"cislo": cislo, "chyby": len(chyby), "casti": len(absolutny["parts"])})
        return len(chyby), chyby, absolutny

    try:
        najlepsi = None  

        if args.mock:
            popis = copy.deepcopy(MOCK_ODPOVEDE[args.prompt.lower().strip()])
            pocet, chyby, absolutny = zaznamenaj("3_navrh_0", popis, info["navrhy"], 0)
            najlepsi = (pocet, popis, chyby, absolutny, "navrh_0")
        else:
            koncept = zmeraj("koncept", konceptualizuj, args.prompt, args.model_text)
            uloz_text(beh, "1_koncept.txt", koncept)

            plan = zmeraj("plan", planuj, koncept, args.model_text)
            uloz_text(beh, "2_plan.txt", plan)


            for i in range(args.navrhy):
                teplota = round(0.3 + 0.3 * i, 1)
                try:
                    popis = zmeraj(f"navrh_{i}", modeluj, koncept, plan, args.model_kod, teplota, i + 1)
                except ValueError as chyba:  
                    uloz_text(beh, f"3_navrh_{i}_kontrola.txt", f"Odpoveď nebola čitateľný JSON: {chyba}")
                    info["navrhy"].append({"cislo": i, "chyby": None, "casti": 0})
                    continue
                pocet, chyby, absolutny = zaznamenaj(f"3_navrh_{i}", popis, info["navrhy"], i)
                if absolutny["parts"] and (najlepsi is None or pocet < najlepsi[0]):
                    najlepsi = (pocet, popis, chyby, absolutny, f"navrh_{i}")
                if pocet == 0:
                    break  


            for k in range(MAX_OPRAV):
                if najlepsi is None or najlepsi[0] == 0:
                    break
                chyby_text = "\n".join(f"- {c}" for c in najlepsi[2])
                try:
                    popis = zmeraj(f"oprava_{k + 1}", oprav, koncept, plan, najlepsi[1], chyby_text, args.model_kod, 100 + k)
                except ValueError as chyba:
                    uloz_text(beh, f"4_oprava_{k + 1}_kontrola.txt", f"Odpoveď nebola čitateľný JSON: {chyba}")
                    info["opravy"].append({"cislo": k + 1, "chyby": None, "casti": 0})
                    continue
                pocet, chyby, absolutny = zaznamenaj(f"4_oprava_{k + 1}", popis, info["opravy"], k + 1)
                if absolutny["parts"] and pocet < najlepsi[0]:
                    najlepsi = (pocet, popis, chyby, absolutny, f"oprava_{k + 1}")

        if najlepsi is None:
            raise ValueError("Žiadny návrh nevytvoril použiteľný JSON.")
        pocet_chyb, popis, _, absolutny, odkial = najlepsi
        info["vybrany"] = odkial
        info["zostavajuce_chyby"] = pocet_chyb

        validuj(absolutny)
        uloz_json(beh, "5_vysledok.json", popis)
        uloz_json(beh, "5_vysledok_suradnice.json", absolutny)

        skript = vytvor_blender_skript(absolutny)
        uloz_text(beh, "scene.py", skript)
        uloz_text(BEHY, "posledny_scene.py", skript)
        info["stav"] = "ok"

    except Exception as chyba:
        info["stav"] = f"chyba: {chyba}"
        raise

    finally:
        info["casy_s"]["spolu"] = round(time.perf_counter() - start_behu, 1)
        uloz_json(beh, "0_info.json", info)
        print(f"Vystupy behu: {beh}")


if __name__ == "__main__":
    main()
