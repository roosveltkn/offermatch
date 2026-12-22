"""Lance analyze() sur les 3 paires de data/paires.json avec le vrai modèle.

Fichier : backend/analyze_demo.py   (uv run python analyze_demo.py)
Pas de test pour ce fichier : il ne fait que charger, appeler et afficher.
"""

import json
import os
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from backend.analyze import AnalyseEchouee, analyze, charger_prompt
from backend.chat import cout_estime

ICI = Path(__file__).parent
VERSION_PROMPT = "match_v1"


def cout_texte(modele: str, entree: int, sortie: int) -> str:
    try:
        return f"${cout_estime(modele, entree, sortie):.5f}"
    except ValueError:
        return "inconnu (modèle absent de PRIX)"


def main() -> None:
    load_dotenv()
    modele = os.environ["LLM_MODEL"]
    client = anthropic.Anthropic(
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        base_url="https://ai-gateway.vercel.sh",
    )
    system = charger_prompt(ICI / "prompts" / f"{VERSION_PROMPT}.md")
    paires = json.loads((ICI / "data" / "paires.json").read_text(encoding="utf-8"))
    total_entree = total_sortie = 0

    print(f"Prompt : {VERSION_PROMPT} | Modèle : {modele}")
    for paire in paires:
        print(f"\n=== {paire['id']} (attendu : {paire['attendu']}) ===")
        try:
            res = analyze(client, modele, system, paire["cv"], paire["offre"])
        except AnalyseEchouee as e:
            print(f"Échec de l'analyse : {e}")
            continue
        except anthropic.APIStatusError as e:
            print(f"Erreur API {e.status_code} : {e.message}")
            continue
        except anthropic.APIConnectionError:
            print("Erreur : problème de connexion à l'API.")
            continue

        r = res.rapport
        total_entree += res.tokens_entree
        total_sortie += res.tokens_sortie
        ecart = "OK" if r.verdict == paire["attendu"] else "ÉCART"
        print(f"Score {r.score} | verdict {r.verdict} | {ecart} | tentatives {res.tentatives}")
        print(f"Résumé : {r.resume}")
        for c in r.competences:
            marque = "✓" if c.present_dans_cv else "✗"
            preuve = f" ← « {c.preuve} »" if c.preuve else ""
            print(f"  {marque} {c.nom}{preuve}")
        print(
            f"Tokens {res.tokens_entree} in / {res.tokens_sortie} out, "
            f"coût {cout_texte(modele, res.tokens_entree, res.tokens_sortie)}"
        )

    print(
        f"\nTotal : {total_entree} in / {total_sortie} out, "
        f"coût {cout_texte(modele, total_entree, total_sortie)}"
    )


if __name__ == "__main__":
    main()
