import json

import anthropic
import httpx2
import pytest

from backend.chat import Conversation, cout_estime, envoyer, texte_reponse

MODELE = "google/gemini-2.5-flash"


def fausse_reponse(texte: str, entree: int = 10, sortie: int = 5, stop: str = "end_turn") -> dict:
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": MODELE,
        "content": [{"type": "text", "text": texte}],
        "stop_reason": stop,
        "stop_sequence": None,
        "usage": {"input_tokens": entree, "output_tokens": sortie},
    }


def client_simule(handler) -> anthropic.Anthropic:
    return anthropic.Anthropic(
        api_key="test",
        base_url="https://ai-gateway.vercel.sh",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )


# --- cout_estime ---

def test_cout_un_million_de_chaque():
    assert cout_estime(MODELE, 1_000_000, 1_000_000) == pytest.approx(2.80)


def test_cout_petit_appel():
    assert cout_estime(MODELE, 1200, 300) == pytest.approx(0.00111)


def test_cout_modele_inconnu():
    with pytest.raises(ValueError):
        cout_estime("modele/inconnu", 10, 10)


# --- texte_reponse ---

def test_texte_reponse_concatene_les_blocs_texte():
    data = fausse_reponse("Bonjour")
    data["content"].append({"type": "text", "text": " KN"})
    msg = anthropic.types.Message.model_validate(data)
    assert texte_reponse(msg) == "Bonjour KN"


# --- envoyer ---

def test_envoyer_garde_l_historique_et_cumule_les_tokens():
    corps_recus: list[dict] = []
    reponses = iter([fausse_reponse("Salut !", 12, 4), fausse_reponse("Tu t'appelles KN.", 30, 6)])

    def handler(request: httpx2.Request) -> httpx2.Response:
        corps_recus.append(json.loads(request.content))
        return httpx2.Response(200, json=next(reponses))

    conv = Conversation(system="Tu réponds en français, en une phrase.")
    client = client_simule(handler)
    envoyer(client, conv, MODELE, "Je m'appelle KN")
    r2 = envoyer(client, conv, MODELE, "Comment je m'appelle ?")

    assert texte_reponse(r2) == "Tu t'appelles KN."
    assert [m["role"] for m in conv.messages] == ["user", "assistant", "user", "assistant"]
    assert conv.tokens_entree == 42
    assert conv.tokens_sortie == 10
    # Le 2e appel envoie tout l'historique et le system prompt
    assert corps_recus[1]["system"] == "Tu réponds en français, en une phrase."
    assert [m["role"] for m in corps_recus[1]["messages"]] == ["user", "assistant", "user"]
    assert corps_recus[1]["model"] == MODELE


def test_envoyer_renvoie_le_stop_reason():
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(200, json=fausse_reponse("Réponse coup", stop="max_tokens"))

    conv = Conversation(system="")
    r = envoyer(client_simule(handler), conv, MODELE, "Raconte une longue histoire", max_tokens=5)
    assert r.stop_reason == "max_tokens"


def test_erreur_api_ne_laisse_pas_l_historique_casse():
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(429, json={"type": "error", "error": {"type": "rate_limit_error", "message": "trop vite"}})

    conv = Conversation(system="")
    with pytest.raises(anthropic.RateLimitError):
        envoyer(client_simule(handler), conv, MODELE, "Bonjour")
    assert conv.messages == []
    assert conv.tokens_entree == 0


def test_erreur_de_connexion():
    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("pas de réseau")

    conv = Conversation(system="")
    with pytest.raises(anthropic.APIConnectionError):
        envoyer(client_simule(handler), conv, MODELE, "Bonjour")
    assert conv.messages == []


def test_reinitialiser():
    conv = Conversation(system="s", messages=[{"role": "user", "content": "x"}], tokens_entree=3, tokens_sortie=2)
    conv.reinitialiser()
    assert conv.messages == [] and conv.tokens_entree == 0 and conv.tokens_sortie == 0
    assert conv.system == "s"
