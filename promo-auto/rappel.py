#!/usr/bin/env python3
"""Lit calendrier.json et écrit le rappel du jour (titre + corps) pour GitHub Actions."""
import json, datetime, os, pathlib
ici = pathlib.Path(__file__).resolve().parent
cal = json.loads((ici / "calendrier.json").read_text(encoding="utf-8"))
auj = os.environ.get("DATE_FORCEE") or datetime.date.today().isoformat()
jour = [e for e in cal if e["date"] == auj]
if not jour:
    print("Rien de prévu aujourd'hui."); raise SystemExit(0)
corps = [f"Programme promo FactureMicro du {auj} (jour {jour[0]['jour']}/30). Fermez ce ticket quand c'est fait.\n"]
for e in jour:
    corps.append(f"\n### {e['canal']}\n")
    if e["action"]: corps.append(f"- [ ] {e['action']}\n")
    if e["texte"]: corps.append("\nTexte à copier :\n\n```\n" + e["texte"] + "\n```\n")
pathlib.Path("rappel-titre.txt").write_text(f"Promo jour {jour[0]['jour']} : " + ", ".join(sorted({e['canal'] for e in jour})), encoding="utf-8")
pathlib.Path("rappel-corps.md").write_text("".join(corps), encoding="utf-8")
print("Rappel prêt.")
