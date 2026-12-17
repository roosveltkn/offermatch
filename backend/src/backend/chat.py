"""Briques d'un chat multi-tours avec l'API Messages.

Fichier : backend/src/backend/chat.py
Tout ce qui est logique va ici (testable). chat_cli.py ne fait que input()/print().
"""

from dataclasses import dataclass, field

import anthropic
from anthropic.types import Message, MessageParam


# Prix en dollars par million de tokens : (entrée, sortie).
# Source : page du modèle sur Vercel AI Gateway, lue le 17 déc. 2026.
PRIX: dict[str, tuple[float, float]] = {
    "google/gemini-2.5-flash": (0.30, 2.50),
}


def cout_estime(modele: str, tokens_entree: int, tokens_sortie: int) -> float:
    """Coût en dollars d'un appel. ValueError si le modèle n'est pas dans PRIX."""
    if modele not in PRIX:
        raise ValueError(f"Modèle inconnu : {modele}")
    prix_entree, prix_sortie = PRIX[modele]
    return (tokens_entree / 1_000_000) * prix_entree + (tokens_sortie / 1_000_000) * prix_sortie


def texte_reponse(message: Message) -> str:
    """Concatène le texte de tous les blocs de type "text" de message.content."""
    return "".join(bloc.text for bloc in message.content if bloc.type == "text")


@dataclass
class Conversation:
    system: str
    messages: list[MessageParam] = field(default_factory=list)
    tokens_entree: int = 0
    tokens_sortie: int = 0

    def reinitialiser(self) -> None:
        """Vide l'historique et remet les compteurs à zéro (garde le system)."""
        self.tokens_entree = 0
        self.tokens_sortie = 0
        self.messages = []


def envoyer(
    client: anthropic.Anthropic,
    conv: Conversation,
    modele: str,
    texte: str,
    max_tokens: int = 1024,
) -> Message:
    """Ajoute le message utilisateur, appelle l'API avec tout l'historique
    et le system prompt, ajoute la réponse de l'assistant, cumule les tokens.

    Si l'appel lève une erreur du SDK, l'historique doit revenir à son état
    d'avant (pas de message utilisateur orphelin), puis l'erreur remonte.
    """
    conv.messages.append({"role": "user", "content": texte})
    try:
        response = client.messages.create(
            model=modele,
            max_tokens=max_tokens,
            messages=conv.messages,
            system=conv.system,
        )
    except anthropic.AnthropicError:
        # Annule le message utilisateur orphelin, puis relance l'erreur
        conv.messages.pop()
        raise
    conv.messages.append({"role": "assistant", "content": texte_reponse(response)})
    conv.tokens_entree += response.usage.input_tokens
    conv.tokens_sortie += response.usage.output_tokens
    return response
