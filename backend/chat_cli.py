import os

import anthropic
from dotenv import load_dotenv

from backend.chat import Conversation, cout_estime, envoyer, texte_reponse

SYSTEM = (
    "Tu es l'assistant d'OfferMatch, qui aide à analyser des offres d'emploi "
    "et à les comparer au profil d'un candidat. "
    "Tu réponds toujours en français, sur un ton clair et professionnel, "
    "en trois phrases maximum sauf si on te demande plus de détails."
)


def main() -> None:
    load_dotenv()
    modele = os.environ["LLM_MODEL"]
    client = anthropic.Anthropic(
        api_key=os.environ["AI_GATEWAY_API_KEY"],
        base_url="https://ai-gateway.vercel.sh",
    )
    conv = Conversation(system=SYSTEM)
    print("Chat OfferMatch. /reset pour recommencer, /quit pour sortir.")
    while True:
        try:
            texte = input("\nToi > ").strip()
        except (KeyboardInterrupt, EOFError):
            print()
            break
        if not texte:
            continue
        if texte == "/quit":
            break
        if texte == "/reset":
            conv.reinitialiser()
            print("Historique vidé.")
            continue
        try:
            msg = envoyer(client, conv, modele, texte)
        except anthropic.RateLimitError:
            print("Erreur : trop d'appels. Attends un peu et réessaie.")
            continue
        except anthropic.APIConnectionError:
            print("Erreur : problème de connexion à l'API. Vérifie ta connexion.")
            continue
        except anthropic.APIStatusError as e:
            print(
                f"Code ${e.status_code} :"
                f"Message:  ${e.message}"
            )
            continue
        print(f"Assistant > {texte_reponse(msg)}")
        if msg.stop_reason == "max_tokens":
            print("(Réponse tronquée : limite de tokens atteinte.)")
        entree, sortie = msg.usage.input_tokens, msg.usage.output_tokens
        try:
            cout_appel = f"${cout_estime(modele, entree, sortie):.5f}"
            cout_total = f"${cout_estime(modele, conv.tokens_entree, conv.tokens_sortie):.5f}"
        except ValueError:
            cout_appel = cout_total = "inconnu (modèle absent de PRIX)"
        print(
            f"Stats : appel {entree} in / {sortie} out, coût {cout_appel} | "
            f"cumul {conv.tokens_entree} in / {conv.tokens_sortie} out, coût {cout_total}"
        )


if __name__ == "__main__":
    main()
