"""Tests de référence de la séance prompt + structured outputs.

Fichier : backend/tests/test_analyze.py
Aucun appel réseau : le client Anthropic tourne sur un transport simulé.
"""

import json
from pathlib import Path

import anthropic
import httpx2
import pytest
from pydantic import ValidationError

from backend.analyze import (
    AnalyseEchouee,
    Competence,
    MatchReport,
    analyze,
    charger_prompt,
    construire_message,
    extraire_json,
)

MODELE = "google/gemini-2.5-flash"
BACKEND = Path(__file__).resolve().parents[1]

RAPPORT_OK = {
    "score": 82,
    "verdict": "fort",
    "competences": [
        {"nom": "React", "present_dans_cv": True, "preuve": "React et Next.js depuis 2022"},
        {"nom": "Tests automatisés", "present_dans_cv": True, "preuve": "Vitest et Playwright"},
    ],
    "points_forts": ["4 ans de React"],
    "lacunes": [],
    "resume": "Profil très proche de l'offre.",
}


def fausse_reponse(texte: str, entree: int = 100, sortie: int = 50, stop: str = "end_turn") -> dict:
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


def client_simule(textes: list[str], corps_recus: list[dict], stop: str = "end_turn") -> anthropic.Anthropic:
    """Client dont chaque appel renvoie le texte suivant de `textes`."""
    reponses = iter(textes)

    def handler(request: httpx2.Request) -> httpx2.Response:
        corps_recus.append(json.loads(request.content))
        return httpx2.Response(200, json=fausse_reponse(next(reponses), stop=stop))

    return anthropic.Anthropic(
        api_key="test",
        base_url="https://ai-gateway.vercel.sh",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )


# --- MatchReport ---

def test_rapport_valide():
    r = MatchReport.model_validate(RAPPORT_OK)
    assert r.score == 82 and r.competences[0].nom == "React"


def test_score_hors_bornes_refuse():
    with pytest.raises(ValidationError):
        MatchReport.model_validate({**RAPPORT_OK, "score": 120})


def test_verdict_incoherent_avec_le_score_refuse():
    with pytest.raises(ValidationError):
        MatchReport.model_validate({**RAPPORT_OK, "score": 30, "verdict": "fort"})


def test_champ_manquant_refuse():
    sans_resume = {k: v for k, v in RAPPORT_OK.items() if k != "resume"}
    with pytest.raises(ValidationError):
        MatchReport.model_validate(sans_resume)


# --- helpers ---

def test_construire_message_utilise_les_balises():
    msg = construire_message("  mon cv  ", "mon offre")
    assert "<cv>\nmon cv\n</cv>" in msg
    assert "<offre>\nmon offre\n</offre>" in msg


def test_extraire_json_enleve_le_bloc_markdown():
    texte = "Voici l'analyse :\n```json\n" + json.dumps(RAPPORT_OK) + "\n```\nBonne journée"
    assert json.loads(extraire_json(texte)) == RAPPORT_OK


def test_charger_prompt_injecte_le_schema(tmp_path: Path):
    fichier = tmp_path / "p.md"
    fichier.write_text("Avant\n{{SCHEMA}}\nAprès", encoding="utf-8")
    texte = charger_prompt(fichier)
    assert "{{SCHEMA}}" not in texte
    assert '"verdict"' in texte and '"competences"' in texte


# --- fichiers du repo ---

def test_le_prompt_v1_existe_et_contient_ses_sections():
    brut = (BACKEND / "prompts" / "match_v1.md").read_text(encoding="utf-8")
    for balise in ("<role>", "<tache>", "<bareme>", "<exemple>", "{{SCHEMA}}"):
        assert balise in brut


def test_trois_paires_de_test():
    paires = json.loads((BACKEND / "data" / "paires.json").read_text(encoding="utf-8"))
    assert len(paires) == 3
    assert all({"id", "cv", "offre"} <= p.keys() for p in paires)


# --- analyze ---

def test_analyze_cas_nominal():
    corps: list[dict] = []
    client = client_simule([json.dumps(RAPPORT_OK)], corps)
    res = analyze(client, MODELE, "SYSTEM", "le cv", "l'offre")

    assert res.rapport.verdict == "fort"
    assert res.tentatives == 1
    assert (res.tokens_entree, res.tokens_sortie) == (100, 50)
    assert len(corps) == 1
    assert corps[0]["model"] == MODELE
    assert corps[0]["system"] == "SYSTEM"
    assert "<cv>" in corps[0]["messages"][0]["content"]
    assert corps[0]["output_config"]["format"]["type"] == "json_schema"


def test_analyze_accepte_un_json_entoure_de_markdown():
    corps: list[dict] = []
    client = client_simule(["```json\n" + json.dumps(RAPPORT_OK) + "\n```"], corps)
    assert analyze(client, MODELE, "S", "cv", "offre").tentatives == 1


def test_analyze_sans_contrainte_n_envoie_pas_output_config():
    corps: list[dict] = []
    client = client_simule([json.dumps(RAPPORT_OK)], corps)
    analyze(client, MODELE, "S", "cv", "offre", contraindre=False)
    assert "output_config" not in corps[0]


def test_analyze_relance_une_fois_si_la_validation_echoue():
    corps: list[dict] = []
    incoherent = json.dumps({**RAPPORT_OK, "score": 30})  # verdict "fort" avec 30 : refusé
    client = client_simule([incoherent, json.dumps(RAPPORT_OK)], corps)
    res = analyze(client, MODELE, "S", "cv", "offre")

    assert res.tentatives == 2
    assert (res.tokens_entree, res.tokens_sortie) == (200, 100)  # les 2 appels comptent
    roles = [m["role"] for m in corps[1]["messages"]]
    assert roles == ["user", "assistant", "user"]
    assert corps[1]["messages"][1]["content"] == incoherent  # sa réponse fautive est renvoyée
    assert "verdict" in corps[1]["messages"][2]["content"]  # avec l'erreur de validation


def test_analyze_abandonne_apres_une_seule_relance():
    corps: list[dict] = []
    client = client_simule(["pas du json", "toujours pas", "jamais appelé"], corps)
    with pytest.raises(AnalyseEchouee):
        analyze(client, MODELE, "S", "cv", "offre")
    assert len(corps) == 2


def test_analyze_reponse_tronquee():
    corps: list[dict] = []
    client = client_simule(['{"score": 8'], corps, stop="max_tokens")
    with pytest.raises(AnalyseEchouee):
        analyze(client, MODELE, "S", "cv", "offre")
    assert len(corps) == 1  # relancer avec le même max_tokens ne servirait à rien


def test_analyze_laisse_remonter_les_erreurs_api():
    def handler(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(429, json={"type": "error", "error": {"type": "rate_limit_error", "message": "trop vite"}})

    client = anthropic.Anthropic(
        api_key="test",
        base_url="https://ai-gateway.vercel.sh",
        max_retries=0,
        http_client=httpx2.Client(transport=httpx2.MockTransport(handler)),
    )
    with pytest.raises(anthropic.RateLimitError):
        analyze(client, MODELE, "S", "cv", "offre")


def test_competence_presente_sans_preuve_refusee():
    with pytest.raises(ValidationError):
        Competence(nom="React", present_dans_cv=True, preuve="  ")


def test_competence_absente_sans_preuve_acceptee():
    assert Competence(nom="Kubernetes", present_dans_cv=False, preuve="").preuve == ""
