from pathlib import Path
import pytest
from python_refresh.seance1 import (
    Chrono,
    OffreInvalide,
    ajouter_tag,
    competences_communes,
    compter_mots,
    construire_url,
    dedoublonner,
    index_offres_actives,
    lire_lignes,
    moyenne,
    normaliser_competences,
    parse_salaire,
    top_n,
    toutes_competences,
    valider_offre,
)

def test_chrono_mesure_une_duree():
    with Chrono() as c:
        sum(range(10_000))
    assert c.duree >= 0

def test_chrono_laisse_passer_l_exception():
    c = Chrono()
    with pytest.raises(ZeroDivisionError):
        with c:
            1 / 0
    assert c.duree >= 0

def test_lire_lignes(tmp_path: Path):
    fichier = tmp_path / "cv.txt"
    fichier.write_text("Python\n\n  React  \n   \nDocker\n", encoding="utf-8")
    assert lire_lignes(fichier) == ["Python", "React", "Docker"]

def test_lire_lignes_fichier_absent(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        lire_lignes(tmp_path / "absent.txt")

def test_valider_offre_ok():
    offre = valider_offre({"titre": "AI Engineer", "salaire": "800 000 FCFA"})
    assert offre == {"titre": "AI Engineer", "salaire": 800000}

def test_valider_offre_sans_titre():
    with pytest.raises(OffreInvalide):
        valider_offre({"titre": "  ", "salaire": "1000"})

def test_valider_offre_salaire_invalide_garde_la_cause():
    with pytest.raises(OffreInvalide) as exc:
        valider_offre({"titre": "Dev", "salaire": "à négocier"})
    assert isinstance(exc.value.__cause__, ValueError)


@pytest.mark.parametrize(
    "texte, attendu",
    [("450000", 450000), ("450 000 FCFA", 450000), (" 1 200 000 fcfa ", 1200000)],
)
def test_parse_salaire(texte, attendu):
    assert parse_salaire(texte) == attendu

@pytest.mark.parametrize("texte", [
    "", "à négocier", "FCFA",
    "2 ans d'expérience", "450 000 ou 500 000", "450000-500000",
])
def test_parse_salaire_invalide(texte):
    with pytest.raises(ValueError):
        parse_salaire(texte)

def test_ajouter_tag_pas_de_liste_partagee():
    assert ajouter_tag("python") == ["python"]
    assert ajouter_tag("react") == ["react"]

def test_ajouter_tag_liste_fournie():
    tags = ["sql"]
    assert ajouter_tag("python", tags) == ["sql", "python"]

def test_construire_url_trie_et_ignore_none():
    url = construire_url("https://api.test/offres", ville="Douala", contrat="cdi", salaire_min=None)
    assert url == "https://api.test/offres?contrat=cdi&ville=Douala"

def test_construire_url_sans_parametre():
    assert construire_url("https://api.test/offres") == "https://api.test/offres"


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

def test_top_n_trie_par_score_puis_nom():
    scores = {"ana": 80, "bob": 95, "cleo": 80, "dan": 60}
    assert top_n(scores, 3) == [("bob", 95), ("ana", 80), ("cleo", 80)]

def test_top_n_plus_grand_que_la_taille():
    assert top_n({"a": 1}, 5) == [("a", 1)]

def test_normaliser_competences():
    assert normaliser_competences(["  Python ", "", "REACT", "   "]) == ["python", "react"]

def test_index_offres_actives():
    offres = [
        {"id": 1, "titre": "Dev Python", "active": True},
        {"id": 2, "titre": "Dev Java", "active": False},
        {"id": 3, "titre": "AI Engineer", "active": True},
    ]
    assert index_offres_actives(offres) == {1: "Dev Python", 3: "AI Engineer"}

def test_index_offres_sans_cle_active():
    assert index_offres_actives([{"id": 7, "titre": "X"}]) == {}

def test_toutes_competences():
    offres = [{"competences": ["Python", "SQL"]}, {"competences": ["python", "Docker"]}, {}]
    assert toutes_competences(offres) == {"python", "sql", "docker"}


def test_moyenne():
    assert moyenne(10, 12, 14) == 12

def test_moyenne_un_seul_argument():
    assert moyenne(7.5) == 7.5

def test_moyenne_sans_argument():
    with pytest.raises(ValueError):
        moyenne()