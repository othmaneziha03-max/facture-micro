#!/usr/bin/env python3
"""Publie le post du jour de file-posts.json sur les comptes FactureMicro (Bluesky, Mastodon).
Aucune dépendance. Les identifiants viennent des secrets GitHub :
  BLUESKY_IDENTIFIANT, BLUESKY_MOT_DE_PASSE_APP   (mot de passe d'application, pas le vrai)
  MASTODON_INSTANCE (ex. https://mastodon.social), MASTODON_JETON
Un réseau sans secret est simplement ignoré. Le post du jour tourne en boucle sur la file.
"""
import json, os, re, sys, datetime, pathlib, urllib.request

ICI = pathlib.Path(__file__).resolve().parent
posts = json.loads((ICI / "file-posts.json").read_text(encoding="utf-8"))
DEBUT = datetime.date(2026, 12, 8)
auj = datetime.date.fromisoformat(os.environ.get("DATE_FORCEE") or datetime.date.today().isoformat())
brut = posts[(auj - DEBUT).days % len(posts)]
LIEN = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

def http(url, data=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read() or b"{}")

def pour_bluesky(t):
    texte, facets, pos = "", [], 0
    for m in LIEN.finditer(t):
        texte += t[pos:m.start()]
        debut = len(texte.encode("utf-8")); texte += m.group(1)
        facets.append({"index": {"byteStart": debut, "byteEnd": len(texte.encode("utf-8"))},
                       "features": [{"$type": "app.bsky.richtext.facet#link", "uri": m.group(2)}]})
        pos = m.end()
    return texte + t[pos:], facets

def bluesky():
    ident, mdp = os.environ.get("BLUESKY_IDENTIFIANT"), os.environ.get("BLUESKY_MOT_DE_PASSE_APP")
    if not (ident and mdp): print("Bluesky : pas de secrets, ignoré."); return
    s = http("https://bsky.social/xrpc/com.atproto.server.createSession", {"identifier": ident, "password": mdp})
    texte, facets = pour_bluesky(brut)
    rec = {"$type": "app.bsky.feed.post", "text": texte, "facets": facets, "langs": ["fr"],
           "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")}
    r = http("https://bsky.social/xrpc/com.atproto.repo.createRecord",
             {"repo": s["did"], "collection": "app.bsky.feed.post", "record": rec},
             {"Authorization": "Bearer " + s["accessJwt"]})
    print("Bluesky : publié", r.get("uri"))

def mastodon():
    inst, jeton = os.environ.get("MASTODON_INSTANCE"), os.environ.get("MASTODON_JETON")
    if not (inst and jeton): print("Mastodon : pas de secrets, ignoré."); return
    texte = LIEN.sub(lambda m: f"{m.group(1)} : {m.group(2)}", brut) + "\n\n#microentrepreneur #autoentrepreneur #freelance"
    r = http(inst.rstrip("/") + "/api/v1/statuses", {"status": texte, "language": "fr", "visibility": "public"},
             {"Authorization": "Bearer " + jeton})
    print("Mastodon : publié", r.get("url"))

if __name__ == "__main__":
    if "--apercu" in sys.argv:
        print(pour_bluesky(brut)[0]); sys.exit(0)
    erreurs = 0
    for f in (bluesky, mastodon):
        try: f()
        except Exception as e: erreurs += 1; print(f.__name__, "ERREUR :", e)
    sys.exit(1 if erreurs else 0)
