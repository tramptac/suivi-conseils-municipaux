#!/usr/bin/env python3
"""Génère un flux RSS par commune (feed/<slug>.xml) à partir de data/<slug>.json.

Un élément par séance qui a des lignes « essentiel ». La date de l'élément est celle
de sa première apparition dans le flux (gardée dans feed/state.json), pour qu'un service
d'envoi par e-mail (Brevo, campagne RSS) n'envoie chaque séance qu'une fois, même si la
séance est complétée plus tard.

Usage, depuis la racine du dépôt :  python3 tools/feeds.py
"""
import json, os, re, sys, html
from datetime import datetime, timezone
from email.utils import format_datetime

BASE = "https://tramptac.github.io/suivi-conseils-municipaux/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "feed")
STATE = os.path.join(OUT, "state.json")
MAX_ITEMS = 6


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def vote_label(vs):
    """Libellé court pour une ou plusieurs délibérations liées."""
    if not vs:
        return ""
    ks = {v.get("k") for v in vs}
    if ks == {"u"}:
        return "unanimité"
    if len(vs) == 1:
        v = vs[0]
        k = v.get("k")
        if k == "p":
            parts = []
            if "pour" in v: parts.append(f"{v['pour']} pour")
            if v.get("contre"): parts.append(f"{v['contre']} contre")
            if v.get("abst"): parts.append(f"{v['abst']} abstentions")
            lab = ", ".join(parts)
            return ("rejeté : " + lab) if v.get("rej") else lab
        if k == "l":
            return f"{v.get('a')} voix contre {v.get('b')}"
        if k == "a":
            return "sans vote"
        if k == "r":
            return "reporté"
        if k in ("i", "q"):
            return v.get("tag") or ("à vérifier" if k == "q" else "vote non publié")
    if ks <= {"i", "a"}:
        tags = {v.get("tag") for v in vs if v.get("k") == "i"}
        return tags.pop() if len(tags) == 1 else "vote non publié"
    return "votes différents, voir le détail"


def build(slug, recs, state, today):
    meta = next(r for r in recs if r["type"] == "meta")
    nom = meta["nom"]
    sessions = sorted((r for r in recs if r["type"] == "session"), key=lambda r: r["id"], reverse=True)
    delibs = {}
    for r in recs:
        if r["type"] == "delib":
            delibs[(r["s"], str(r["n"]))] = r
    ess = {}
    for r in recs:
        if r["type"] == "essentiel":
            ess.setdefault(r["s"], []).append(r)
    items = []
    for s in sessions:
        lines = ess.get(s["id"])
        if not lines:
            continue
        guid = f"{slug}-{s['id']}"
        first = state.setdefault(guid, today)
        n_points = sum(1 for k in delibs if k[0] == s["id"])
        lis = []
        for e in lines:
            vs = [delibs[(s["id"], n)]["v"] for n in e.get("n", []) if (s["id"], n) in delibs]
            lab = e.get("vt") or vote_label(vs)
            lis.append(f"<li>{e['c']}" + (f" <i>({html.escape(lab)})</i>" if lab else "") + "</li>")
        link = BASE + "#" + slug
        body = (f"<p>{n_points} points à l'ordre du jour. L'essentiel :</p><ul>{''.join(lis)}</ul>"
                f"<p><a href=\"{link}\">Voir toutes les décisions et les votes</a></p>"
                "<p><small>Résumé rédigé par une IA à partir des documents officiels ; le document d'origine fait foi. "
                "Site citoyen indépendant, non affilié aux mairies.</small></p>")
        label = s["label"]
        label = label[0].lower() + label[1:]
        conseil = "conseil métropolitain" if meta.get("kind") == "epci" else "conseil municipal"
        title = f"{nom} : {conseil} du {label}"
        d = datetime.strptime(first, "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
        items.append((d, f"""  <item>
   <title>{html.escape(title)}</title>
   <link>{html.escape(link)}</link>
   <guid isPermaLink="false">{guid}</guid>
   <pubDate>{format_datetime(d)}</pubDate>
   <description>{html.escape(body)}</description>
  </item>"""))
        if len(items) >= MAX_ITEMS:
            break
    items.sort(key=lambda x: x[0], reverse=True)
    last = format_datetime(items[0][0]) if items else format_datetime(datetime.now(timezone.utc))
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
 <channel>
  <title>{html.escape(nom)} : l'essentiel de chaque conseil</title>
  <link>{BASE}#{slug}</link>
  <atom:link href="{BASE}feed/{slug}.xml" rel="self" type="application/rss+xml"/>
  <description>Suivi citoyen indépendant : l'essentiel de chaque conseil, les votes et les liens vers les documents officiels.</description>
  <language>fr</language>
  <lastBuildDate>{last}</lastBuildDate>
{chr(10).join(i[1] for i in items)}
 </channel>
</rss>
"""


def main():
    today = sys.argv[1] if len(sys.argv) > 1 else datetime.now(timezone.utc).strftime("%Y-%m-%d")
    os.makedirs(OUT, exist_ok=True)
    state = json.load(open(STATE)) if os.path.exists(STATE) else {}
    for fn in sorted(os.listdir(DATA)):
        if not fn.endswith(".json"):
            continue
        slug = fn[:-5]
        recs = json.load(open(os.path.join(DATA, fn)))
        xml = build(slug, recs, state, today)
        with open(os.path.join(OUT, slug + ".xml"), "w") as f:
            f.write(xml)
        print("feed/" + slug + ".xml")
    with open(STATE, "w") as f:
        json.dump(dict(sorted(state.items())), f, ensure_ascii=False, indent=0)
        f.write("\n")


if __name__ == "__main__":
    main()
