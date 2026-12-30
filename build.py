#!/usr/bin/env python3
"""Construit le site à partir des fichiers fiches/<Spécialité>/*.md.

Usage : python3 build.py   (BROUILLONS=1 python3 build.py pour voir aussi les brouillons)
- compare chaque fiche à la version précédente (historique.json)
- si elle a changé : date du jour + liste des sections ajoutées / modifiées
- écrit site/fiches.js et les Markdown téléchargeables dans site/md/
Aucune installation nécessaire (Python 3.9 ou plus).
"""
import datetime, hashlib, json, os, re, sys, unicodedata
from pathlib import Path

import outils_md

ICI = Path(__file__).resolve().parent
FICHES, SITE, HISTO = ICI / "fiches", ICI / "site", ICI / "historique.json"


def aujourdhui():
    if os.environ.get("DATE_BUILD"):
        return os.environ["DATE_BUILD"]
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("Europe/Paris")).date().isoformat()
    except Exception:
        return datetime.date.today().isoformat()


def slug(texte):
    t = texte.replace("œ", "oe").replace("Œ", "oe").replace("æ", "ae")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def lire(chemin):
    """Sépare les propriétés (entre ---) et le corps. Accepte les listes façon Obsidian."""
    brut = chemin.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    meta, corps = {}, brut
    m = re.match(r"---\n(.*?)\n---[ \t]*(?:\n|$)(.*)", brut, re.S)
    if m:
        corps, cle = m[2], None
        for ligne in m[1].split("\n"):
            item = re.match(r"\s*-\s+(.*)", ligne)
            prop = re.match(r"([\w-]+)\s*:\s*(.*)", ligne)
            if item and cle:
                meta[cle] = ", ".join(x for x in (meta[cle], item[1].strip().strip("\"'")) if x)
            elif prop:
                cle = prop[1].lower()
                meta[cle] = prop[2].strip().strip("[]").strip("\"'")
    return meta, corps.strip() + "\n"


def sections(corps):
    """Empreinte de chaque section de niveau 2 : sert à dire ce qui a changé."""
    res, titre = {}, "Introduction"
    blocs = {titre: []}
    for ligne in corps.split("\n"):
        m = re.match(r"##\s+(.+)", ligne)
        if m:
            titre = m[1].strip()
            blocs.setdefault(titre, [])
        else:
            blocs[titre].append(ligne.rstrip())
    for t, lignes in blocs.items():
        texte = "\n".join(lignes).strip()
        if texte or t != "Introduction":
            res[t] = hashlib.sha256(texte.encode()).hexdigest()[:16]
    return res


def comparer(avant, apres):
    items = [f"Ajout : {t}" for t in apres if t not in avant]
    items += [f"Modification : {t}" for t in apres if t in avant and avant[t] != apres[t]]
    items += [f"Suppression : {t}" for t in avant if t not in apres]
    return items


def suivre(histo, cle, titre, corps, statut, note, jour, creation):
    """Met à jour l'historique d'un fichier et renvoie ses entrées."""
    sec, h = sections(corps), histo.get(cle)
    if h is None:
        h = histo[cle] = {"entrees": []}
        items = [creation]
    else:
        items = comparer(h["sections"], sec)
        if h["statut"] != statut:
            items.append(f"Statut : {statut}")
        if note and note != h["note"]:
            items = [note] + items
    if items:
        e = h["entrees"]
        if e and e[0]["date"] == jour:
            e[0]["items"] = items + [i for i in e[0]["items"] if i not in items]
        else:
            e.insert(0, {"date": jour, "items": items})
        print(f"{titre} : {' ; '.join(items)}")
    h.update(sections=sec, statut=statut, note=note)
    return h["entrees"]


def outils(histo, jour):
    """Lit scores/ et formules/. S'arrête, sans rien écrire, si un fichier a un problème."""
    lus, erreurs = [], []
    for dossier, prefixe, lire_un in (("scores", "score", outils_md.score), ("formules", "formule", outils_md.formule)):
        for f in sorted((ICI / dossier).glob("*.md")):
            meta, corps = lire(f)
            titre, cle = meta.get("titre") or f.stem, f"{prefixe}-{slug(f.stem)}"
            try:
                lus.append((lire_un(meta, corps, titre, cle), cle, titre, corps, meta))
            except outils_md.Probleme as e:
                erreurs.append(f"- {dossier}/{f.name} : {e}")
    if erreurs:
        sys.exit("Rien n'a été mis à jour. À corriger :\n" + "\n".join(erreurs))
    js = []
    for code, cle, titre, corps, meta in lus:
        e = suivre(histo, cle, titre, corps, "", meta.get("note", ""), jour, "Création")
        js.append(code[:-1] + f', "cree": "{e[-1]["date"]}", "maj": "{e[0]["date"]}"}}')
    return "window.OUTILS_MD = [\n" + ",\n".join(js) + "\n];\n"


def main():
    jour = aujourdhui()
    histo = json.loads(HISTO.read_text(encoding="utf-8")) if HISTO.exists() else {}
    (SITE / "md").mkdir(parents=True, exist_ok=True)
    js_outils = outils(histo, jour)
    sortie, vus, en_ligne, caches = [], {}, set(), []

    for f in sorted(FICHES.rglob("*.md")):
        if any(p.startswith(".") for p in f.relative_to(FICHES).parts):
            continue
        meta, corps = lire(f)
        dossier = f.relative_to(FICHES).parts[0] if f.parent != FICHES else ""
        titre = meta.get("titre") or f.stem
        s = slug(f.stem)
        if s in vus:
            sys.exit(f"Erreur : {f.name} et {vus[s]} donnent la même adresse « {s} ».")
        vus[s] = f.name
        statut = (meta.get("statut") or "brouillon").lower()
        # un brouillon reste hors du site et n'a pas de date : elle démarre à sa validation
        if slug(statut) not in ("validee", "valide") and not os.environ.get("BROUILLONS"):
            caches.append(titre)
            continue
        en_ligne.add(s)
        note = meta.get("note", "")
        entrees = suivre(histo, s, titre, corps, statut, note, jour, "Création de la fiche")
        maj = entrees[0]["date"]

        tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
        motifs = [t.strip() for t in meta.get("motifs", "").split(",") if t.strip()]
        props = {"titre": titre, "specialite": unicodedata.normalize("NFC", dossier) or meta.get("specialite") or "Autre",
                 "tags": ", ".join(tags),
                 "motifs": ", ".join(motifs), "statut": statut,
                 "cree": entrees[-1]["date"], "maj": maj}
        md = "---\n" + "\n".join(f"{k}: {v}" for k, v in props.items()) + "\n---\n\n" + corps
        md += "\n## Historique\n\n" + "\n".join(
            f"- {e['date']} : {' ; '.join(e['items'])}" for e in entrees) + "\n"
        (SITE / "md" / f"{s}.md").write_text(md, encoding="utf-8")
        sortie.append({**props, "tags": tags, "motifs": motifs, "slug": s, "corps": corps, "historique": entrees})

    (SITE / "outils-md.js").write_text(js_outils, encoding="utf-8")
    for vieux in (SITE / "md").glob("*.md"):
        if vieux.stem not in en_ligne:
            vieux.unlink()

    HISTO.write_text(json.dumps(histo, ensure_ascii=False, indent=1), encoding="utf-8")
    (SITE / "fiches.js").write_text(
        "window.FICHES = " + json.dumps(sortie, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    poids = sum(p.stat().st_size for p in SITE.rglob("*") if p.is_file())
    if caches:
        print("Brouillons non affichés : " + ", ".join(caches))
    print(f"{len(sortie)} fiche(s) en ligne, site de {poids/1024:.0f} Ko.")


if __name__ == "__main__":
    main()
