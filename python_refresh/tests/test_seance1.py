from pathlib import Path
import pytest
from python_refresh.seance1 import (
    # Chrono,
    # OffreInvalide,
    # ajouter_tag,
    competences_communes,
    compter_mots,
    # construire_url,
    dedoublonner,
    # index_offres_actives,
    # lire_lignes,
    # moyenne,
    # normaliser_competences,
    # parse_salaire,
    # top_n,
    # toutes_competences,
    # valider_offre,
)

def test_dedoublonner_garde_l_ordre():
    assert dedoublonner(["python", "react", "python", "docker"]) == ["python", "react", "docker"]

def test_dedoublonner_vide():
    assert dedoublonner([]) == []

def test_compter_mots():
    assert compter_mots("Python python FastAPI") == {"python": 2, "fastapi": 1}

def test_compter_mots_espaces_multiples():
    assert compter_mots("  a   b  a ") == {"a": 2, "b": 1}

def test_compter_mots_vide():
    assert compter_mots("") == {}

def test_competences_communes():
    communes, manquantes = competences_communes({"python", "react"}, {"python", "docker", "sql"})
    assert communes == {"python"}
    assert manquantes == {"docker", "sql"}

def test_competences_communes_cv_vide():
    assert competences_communes(set(), {"sql"}) == (set(), {"sql"})