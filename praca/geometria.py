import math

TOLERANCIA = 0.01    
MAX_ROZMER = 2.0 
MIN_ROZMER = 0.05


def _rotacna_matica(rx, ry, rz):
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return [
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ]


def obal(cast):
    """Vrati (minimum, maximum) obaloveho kvadra casti ako dva zoznamy [x, y, z]."""
    loc = cast["location"]
    pol = [d / 2 for d in cast["dimensions"]]
    rot = cast.get("rotation_euler", [0, 0, 0])
    R = _rotacna_matica(*rot)

    rohy = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                lokalny = [sx * pol[0], sy * pol[1], sz * pol[2]]
                svetovy = [loc[i] + sum(R[i][j] * lokalny[j] for j in range(3)) for i in range(3)]
                rohy.append(svetovy)

    minimum = [min(r[i] for r in rohy) for i in range(3)]
    maximum = [max(r[i] for r in rohy) for i in range(3)]
    return minimum, maximum


def _medzera(a, b):
    return [max(0.0, a[0][i] - b[1][i], b[0][i] - a[1][i]) for i in range(3)]


def _vzdialenost(a, b):
    return math.sqrt(sum(m * m for m in _medzera(a, b)))


def posun_na_podlahu(popis):
    """Posunie cely objekt tak, aby jeho najnizsi bod bol v z = 0. Vrati velkost posunu."""
    spodok = min(obal(c)[0][2] for c in popis["parts"])
    posun = -spodok
    if abs(posun) > 1e-6:
        for cast in popis["parts"]:
            cast["location"][2] = round(cast["location"][2] + posun, 4)
    return posun


def skontroluj_geometriu(popis):
    """Vrati (chyby, upozornenia). Chyby sa posielaju modelu na opravu, upozornenia len do logu."""
    casti = popis["parts"]
    mena = [c["name"] for c in casti]
    obaly = [obal(c) for c in casti]
    chyby, upozornenia = [], []

    for i in range(len(casti)):
        for j in range(i + 1, len(casti)):
            rovnake_miesto = all(abs(casti[i]["location"][k] - casti[j]["location"][k]) < TOLERANCIA for k in range(3))
            rovnake_rozmery = all(abs(casti[i]["dimensions"][k] - casti[j]["dimensions"][k]) < TOLERANCIA for k in range(3))
            if rovnake_miesto and rovnake_rozmery:
                chyby.append(
                    f"Parts '{mena[i]}' and '{mena[j]}' are at the same place "
                    f"{_fmt(casti[i]['location'])} with the same dimensions. "
                    f"If they are two different parts, give them a different position or side."
                )

    pri_zemi = [i for i in range(len(casti)) if obaly[i][0][2] <= TOLERANCIA]
    spojene = set(pri_zemi)
    fronta = list(pri_zemi)
    while fronta:
        i = fronta.pop()
        for j in range(len(casti)):
            if j not in spojene and _vzdialenost(obaly[i], obaly[j]) <= TOLERANCIA:
                spojene.add(j)
                fronta.append(j)

    for i in range(len(casti)):
        if i in spojene:
            continue
        kandidati = spojene if spojene else set(range(len(casti))) - {i}
        if not kandidati:
            continue
        j = min(kandidati, key=lambda k: _vzdialenost(obaly[i], obaly[k]))
        m = _medzera(obaly[i], obaly[j])
        veta = (
            f"Part '{mena[i]}' is floating: it does not touch any part connected to the ground. "
            f"The nearest is '{mena[j]}', gap {_vzdialenost(obaly[i], obaly[j]):.2f} m "
            f"(x: {m[0]:.2f}, y: {m[1]:.2f}, z: {m[2]:.2f})."
        )
        if m[2] > 0 and obaly[i][0][2] > obaly[j][1][2]:
            veta += (
                f" Bottom of '{mena[i]}' is at z = {obaly[i][0][2]:.2f}, "
                f"top of '{mena[j]}' is at z = {obaly[j][1][2]:.2f}."
            )
        veta += f" Attach '{mena[i]}' (attach_to) to the part it should touch."
        chyby.append(veta)

    celkovo_min = [min(o[0][k] for o in obaly) for k in range(3)]
    celkovo_max = [max(o[1][k] for o in obaly) for k in range(3)]
    rozmer = [celkovo_max[k] - celkovo_min[k] for k in range(3)]
    if max(rozmer) > MAX_ROZMER:
        upozornenia.append(f"The object is larger than {MAX_ROZMER} m: size {_fmt(rozmer)}.")
    if max(rozmer) < MIN_ROZMER:
        upozornenia.append(f"The object is smaller than {MIN_ROZMER} m: size {_fmt(rozmer)}.")

    return chyby, upozornenia


def _fmt(v):
    return "[" + ", ".join(f"{x:.2f}" for x in v) + "]"
