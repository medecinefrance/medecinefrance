"""Transforme scores/*.md et formules/*.md en calculateurs, après contrôle.

Toute erreur lève Probleme : rien n'est alors mis en ligne."""
import json, math, re

COULEURS = {"vert": 0, "orange": 1, "rouge": 2, "neutre": 3}


class Probleme(Exception):
    pass


def nombre(t):
    t = t.strip().replace(",", ".")
    if not re.fullmatch(r"-?\d+(\.\d+)?", t):
        raise Probleme(f"« {t} » n'est pas un nombre")
    return float(t)


def decoupe(corps):
    res, titre = {}, ""
    for ligne in corps.split("\n"):
        m = re.match(r"##\s+(.+)", ligne)
        if m:
            titre = m[1].strip().lower()
            res[titre] = []
        elif titre and ligne.strip():
            res[titre].append(ligne.strip())
    return res


def puces(sec, nom):
    if not sec.get(nom):
        raise Probleme(f"section « {nom.capitalize()} » absente ou vide")
    return sec[nom]


def niveau(mot):
    if mot.strip().lower() not in COULEURS:
        raise Probleme(f"couleur « {mot.strip()} » inconnue (vert, orange, rouge ou neutre)")
    return COULEURS[mot.strip().lower()]


def commun(meta, sec, titre, slug, type_):
    o = {"type": type_, "slug": slug, "nom": titre, "specialite": meta.get("specialite", ""), "resume": meta.get("resume", ""), "mots": meta.get("tags", "")}
    if sec.get("limites"):
        o["note"] = " ".join(sec["limites"])
    m = re.search(r"\[(.+?)\]\((https?://[^)\s]+)\)", " ".join(sec.get("source", [])))
    if m:
        o["source"] = [m[1], m[2]]
    return o


def score(meta, corps, titre, slug):
    sec = decoupe(corps)
    o = commun(meta, sec, titre, slug, "score")
    items, groupe = [], None
    for l in puces(sec, "critères"):
        if l.startswith("### "):
            groupe = {"t": l[4:].strip(), "o": []}
            items.append(groupe)
            continue
        m = re.match(r"-\s+(.+?)\s*:\s*(-?[\d,.]+)$", l)
        if not m:
            raise Probleme(f"critère illisible : « {l} » (attendu : - Libellé : points)")
        p = nombre(m[2])
        (groupe["o"] if groupe else items).append([m[1], int(p) if p == int(p) else p])
    # tous les totaux possibles
    tot = {0.0}
    for it in items:
        ch = [p for _, p in it["o"]] if isinstance(it, dict) else [0, it[1]]
        if not ch:
            raise Probleme(f"rubrique « {it['t']} » sans choix")
        tot = {round(a + b, 4) for a in tot for b in ch}
    regles = []
    for l in puces(sec, "interprétation"):
        m = re.match(r"-\s+(-?[\d,.]+)(?:\s*(?:-|à)\s*(-?[\d,.]+))?\s*:\s*([^:]+?)\s*:\s*(.+)$", l)
        if not m:
            raise Probleme(f"interprétation illisible : « {l} » (attendu : - 0-1 : vert : texte)")
        a = nombre(m[1])
        regles.append([a, nombre(m[2]) if m[2] else a, niveau(m[3]), m[4]])
    for t in sorted(tot):
        n = sum(a <= t <= b for a, b, *_ in regles)
        if n != 1:
            raise Probleme(f"le total {t:g} n'a pas d'interprétation" if n == 0 else f"le total {t:g} a plusieurs interprétations")
    m = max(tot)
    o.update(items=items, max=int(m) if m == int(m) else m)
    j = json.dumps(o, ensure_ascii=False)
    r = json.dumps(regles, ensure_ascii=False)
    return j[:-1] + f", \"lire\": s => {{ const r = {r}.find(r => s >= r[0] && s <= r[1]); return [r[2], r[3]]; }}}}"


def expression(t, ids):
    """N'accepte que des nombres, les valeurs déclarées, + - * / ( ) et racine()."""
    t = re.sub(r"(\d),(\d)", r"\1.\2", t).replace("×", "*").replace("÷", "/").replace("−", "-")
    py, js, pos = "", "", 0
    for m in re.finditer(r"\s*(\d+(?:\.\d+)?|[^\W\d]\w*|[-+*/()])", t):
        if t[pos:m.start()].strip():
            break
        pos, x = m.end(), m[1]
        if x == "racine":
            py, js = py + "sqrt", js + "Math.sqrt"
        elif x[0].isalpha():
            if x not in ids:
                raise Probleme(f"« {x} » est utilisé dans le calcul mais absent des valeurs")
            py, js = py + f"v[{x!r}]", js + f"v[{json.dumps(x)}]"
        else:
            py, js = py + x, js + x
    if t[pos:].strip():
        raise Probleme(f"calcul illisible à partir de « {t[pos:].strip()} »")
    if "**" in py or "//" in py:
        raise Probleme("opérateur non pris en charge")
    try:
        code = compile(py, "calcul", "eval")
    except SyntaxError:
        raise Probleme(f"calcul mal écrit : « {t} »")
    return code, js


def formule(meta, corps, titre, slug):
    sec = decoupe(corps)
    o = commun(meta, sec, titre, slug, "formule")
    dec, champs = int(meta.get("decimales") or 0), []
    for l in puces(sec, "valeurs"):
        p = [x.strip() for x in re.sub(r"^-\s+", "", l).split(" : ")]
        m = re.fullmatch(r"(-?[\d,.]+)\s*à\s*(-?[\d,.]+)", p[3]) if len(p) == 4 else None
        if not m or not re.fullmatch(r"[a-z]\w*", p[0]):
            raise Probleme(f"valeur illisible : « {l} » (attendu : - ca : Libellé : unité : 1 à 6)")
        champs.append([p[0], p[1], p[2], nombre(m[1]), nombre(m[2])])
    ids = [c[0] for c in champs]
    calculs = []
    for l in puces(sec, "calcul"):
        m = re.match(r"(.+?)\s*\(([^()]*)\)\s*=\s*(.+)$", l)
        if not m:
            raise Probleme(f"calcul illisible : « {l} » (attendu : Nom (unité) = calcul)")
        calculs.append((m[1], m[2], *expression(m[3], ids)))
    regles = []
    for l in puces(sec, "interprétation"):
        m = re.match(r"-\s+(?:(<=|>=|<|>|≤|≥)\s*(-?[\d,.]+)|(sinon))\s*:\s*([^:]+?)\s*:\s*(.+)$", l)
        if not m:
            raise Probleme(f"interprétation illisible : « {l} »")
        op = {"≤": "<=", "≥": ">="}.get(m[1], m[1])
        regles.append(("true" if m[3] else f"r {op} {nombre(m[2]):g}", niveau(m[4]), m[5]))
    if regles[-1][0] != "true":
        raise Probleme("l'interprétation doit finir par « - sinon : couleur : texte »")
    # exemples recalculés
    for l in puces(sec, "exemple"):
        g, _, d = l.lstrip("- ").replace("→", "->").partition("->")
        v = {}
        for x in g.split(";"):
            k, _, n = x.partition("=")
            v[k.strip()] = nombre(n)
        if set(v) != set(ids):
            raise Probleme(f"l'exemple doit donner : {', '.join(ids)}")
        obtenu = eval(calculs[-1][2], {"__builtins__": {}, "sqrt": math.sqrt}, {"v": v})
        if abs(obtenu - nombre(d)) > 0.5 * 10 ** -dec + 1e-9:
            raise Probleme(f"l'exemple donne {obtenu:.{dec}f} au lieu de {d.strip()}".replace(".", ","))
    o.update(champs=champs, formule=" ; ".join(sec["calcul"]))
    nb = f"x => x.toLocaleString('fr-FR', {{minimumFractionDigits: {dec}, maximumFractionDigits: {dec}}})"
    res = ", ".join(f"[{json.dumps(n, ensure_ascii=False)}, nb({js}) + {json.dumps(' ' + u, ensure_ascii=False)}]" for n, u, _, js in calculs)
    avis = " : ".join(f"{c} ? {json.dumps([n, t], ensure_ascii=False)}" for c, n, t in regles) + " : null"
    return json.dumps(o, ensure_ascii=False)[:-1] + (
        f", \"calc\": v => {{ const nb = {nb}, r = Number(({calculs[-1][3]}).toFixed({dec})); "
        f"return {{res: [{res}], avis: {avis}}}; }}}}")
