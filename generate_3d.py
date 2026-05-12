import argparse
import json
import re
import sys
from pathlib import Path


POVOLENE_PRIMITIVA = {"cube", "cylinder", "sphere", "cone"}
DEFAULT_MODEL = "qwen2.5-coder:7b"
DEFAULT_OUTPUT_PATH = "scene.py"

def konceptualizuj(zadanie, model):
    import ollama
    system_prompt = Path("setup_prompt_1.txt").read_text(encoding="utf-8")
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": zadanie},
        ],
        options={"temperature": 0.5},
    )
    rozsireny_popis = odpoved["message"]["content"]
    Path("koncept.txt").write_text(rozsireny_popis, encoding="utf-8")
    return rozsireny_popis

def planuj(zadanie, model):
    import ollama
    system_prompt = Path("setup_prompt_2.txt").read_text(encoding="utf-8")
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": zadanie},
        ],
        options={"temperature": 0.4},
    )
    plan = odpoved["message"]["content"]
    Path("plan.txt").write_text(plan, encoding="utf-8")
    return plan

def modeluj(zadanie, plan, model):
    import ollama
    system_prompt = Path("setup_prompt_3.txt").read_text(encoding="utf-8")
    vstup = f"Zadanie: {zadanie}\n\nPlán častí:\n{plan}"
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": vstup},
        ],
        format="json",
        options={"temperature": 0.3},
    )
    return parsuj_json(odpoved["message"]["content"])

def skontroluj(zadanie, popis, model):
    import ollama
    system_prompt = Path("check_prompt.txt").read_text(encoding="utf-8")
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


def oprav(zadanie, plan, predchadzajuci_popis, kritika, model):
    import ollama
    system_prompt = Path("setup_prompt_3.txt").read_text(encoding="utf-8")
    vstup = (
        f"Zadanie: {zadanie}\n\n"
        f"Plán častí:\n{plan}\n\n"
        f"Predchádzajúci pokus o JSON:\n"
        f"{json.dumps(predchadzajuci_popis, indent=2, ensure_ascii=False)}\n\n"
        f"Kritika od kontrolóra:\n{kritika}\n\n"
        f"Oprav uvedené problémy a vráť nový JSON v rovnakom formáte."
    )
    odpoved = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": vstup},
        ],
        format="json",
        options={"temperature": 0.3},
    )
    return parsuj_json(odpoved["message"]["content"])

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

    povinne = ["name", "primitive", "location", "scale"]

    for i in range(len(popis["parts"])):
        cast = popis["parts"][i]

        for pole in povinne:
            if pole not in cast:
                raise ValueError(f"Cast {i} nema pole '{pole}'.")

        if cast["primitive"] not in POVOLENE_PRIMITIVA:
            raise ValueError(f"Nezname primitivum: {cast['primitive']}")

        for vektor in ["location", "scale"]:
            if len(cast[vektor]) != 3:
                raise ValueError(f"Pole '{vektor}' musi mat 3 hodnoty.")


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
        scale = tuple(cast["scale"])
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


MOCK_ODPOVEDE = {
    "stolicka": {
        "object_name": "stolicka",
        "parts": [
            {"name": "noha_predna_lava", "primitive": "cylinder",
             "location": [-0.4, -0.4, 0.4], "scale": [0.05, 0.05, 0.4],
             "rotation_euler": [0, 0, 0], "color": [0.55, 0.27, 0.07]},
            {"name": "noha_predna_prava", "primitive": "cylinder",
             "location": [0.4, -0.4, 0.4], "scale": [0.05, 0.05, 0.4],
             "rotation_euler": [0, 0, 0], "color": [0.55, 0.27, 0.07]},
            {"name": "noha_zadna_lava", "primitive": "cylinder",
             "location": [-0.4, 0.4, 0.4], "scale": [0.05, 0.05, 0.4],
             "rotation_euler": [0, 0, 0], "color": [0.55, 0.27, 0.07]},
            {"name": "noha_zadna_prava", "primitive": "cylinder",
             "location": [0.4, 0.4, 0.4], "scale": [0.05, 0.05, 0.4],
             "rotation_euler": [0, 0, 0], "color": [0.55, 0.27, 0.07]},
            {"name": "sedak", "primitive": "cube",
             "location": [0, 0, 0.85], "scale": [0.5, 0.5, 0.05],
             "rotation_euler": [0, 0, 0], "color": [0.65, 0.32, 0.10]},
            {"name": "operadlo", "primitive": "cube",
             "location": [0, 0.45, 1.30], "scale": [0.5, 0.05, 0.4],
             "rotation_euler": [0, 0, 0], "color": [0.65, 0.32, 0.10]},
        ],
    },
}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--output", default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--save-json", default=None)
    args = parser.parse_args()

    if args.mock:
        popis = MOCK_ODPOVEDE.get(args.prompt.lower().strip())
        if popis is None:
            print(f"Mock nema '{args.prompt}'. Dostupne: {list(MOCK_ODPOVEDE.keys())}")
            sys.exit(1)
    else:
        koncept = konceptualizuj(args.prompt, args.model)
        plan = planuj(koncept, args.model)
        popis = modeluj(koncept, plan, args.model)
        MAX_POKUSOV_O_OPRAVU = 2
        for pokus in range(MAX_POKUSOV_O_OPRAVU):
            kritika = skontroluj(koncept, popis, args.model)
            Path(f"kritika_{pokus + 1}.txt").write_text(kritika, encoding="utf-8")

            if "STATUS: OK" in kritika:
                break
            popis = oprav(koncept, plan, popis, kritika, args.model)

    validuj(popis)

    if args.save_json:
        Path(args.save_json).write_text(
            json.dumps(popis, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    skript = vytvor_blender_skript(popis)
    Path(args.output).write_text(skript, encoding="utf-8")

    print(f"Hotovo: {args.output}")


if __name__ == "__main__":
    main()
