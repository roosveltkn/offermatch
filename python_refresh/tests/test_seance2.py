import dataclasses

import pytest
from pydantic import ValidationError

from python_refresh.seance2 import (
    Competence,
    MatchReport,
    OffreDict,
    ScoreurMotsCommuns,
    meilleure_offre,
    premier,
    resume_offre,
)

JSON_LLM = """
{
  "score": 72,
  "competences_communes": [" Python", "python", "FastAPI"],
  "competences_manquantes": ["RAG"],
  "resume": "Bon profil backend, manque d'expérience RAG.",
  "recommandation": "postuler"
}
"""

def test_match_report_depuis_json():
    r = MatchReport.model_validate_json(JSON_LLM)
    assert r.score == 72
    assert r.competences_communes == ["python", "fastapi"]
    assert r.competences_manquantes == ["rag"]
    assert r.recommandation == "postuler"

def test_match_report_valeurs_par_defaut():
    r = MatchReport(score=10, competences_communes=[], resume="Hors sujet", recommandation="passer")
    assert r.competences_manquantes == []

@pytest.mark.parametrize(
    "champ, valeur",
    [("score", 120), ("score", -1), ("resume", ""), ("recommandation", "peut-etre")],
)
def test_match_report_refuse_les_valeurs_invalides(champ, valeur):
    data = MatchReport.model_validate_json(JSON_LLM).model_dump()
    data[champ] = valeur
    with pytest.raises(ValidationError):
        MatchReport.model_validate(data)

def test_match_report_aller_retour_json():
    r = MatchReport.model_validate_json(JSON_LLM)
    assert MatchReport.model_validate_json(r.model_dump_json()) == r

def test_competence_defaut_et_egalite():
    assert Competence("python") == Competence("python", 1)

def test_competence_immuable():
    c = Competence("python", 3)
    with pytest.raises(dataclasses.FrozenInstanceError):
        c.niveau = 4  # type: ignore[misc]

@pytest.mark.parametrize("niveau", [0, 6])
def test_competence_niveau_invalide(niveau):
    with pytest.raises(ValueError):
        Competence("python", niveau)

def test_premier():
    assert premier([3, 1, 2]) == 3
    assert premier(["a"]) == "a"

def test_premier_liste_vide():
    assert premier([]) is None

def test_resume_offre():
    offre: OffreDict = {"id": 1, "titre": "AI Engineer", "competences": ["python", "rag", "fastapi"]}
    assert resume_offre(offre) == "AI Engineer (3 compétences)"

def test_resume_offre_avec_salaire():
    offre: OffreDict = {"id": 2, "titre": "Dev", "competences": ["sql"], "salaire": 600000}
    assert resume_offre(offre) == "Dev (1 compétence, 600000 FCFA)"

def test_scoreur_mots_communs():
    s = ScoreurMotsCommuns()
    assert s.score("python react docker", "python docker sql kubernetes") == 0.5
    assert s.score("python", "") == 0.0

def test_meilleure_offre_accepte_tout_scoreur():
    class ScoreurLongueur:
        def score(self, cv: str, offre: str) -> float:
            return float(len(offre))

    offres = ["dev", "ai engineer", "qa"]
    assert meilleure_offre(ScoreurLongueur(), "cv", offres) == "ai engineer"
    assert meilleure_offre(ScoreurMotsCommuns(), "python rag", ["java spring", "python rag fastapi"]) == "python rag fastapi"

def test_meilleure_offre_liste_vide():
    with pytest.raises(ValueError):
        meilleure_offre(ScoreurMotsCommuns(), "python", [])