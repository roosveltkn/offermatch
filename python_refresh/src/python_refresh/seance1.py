import re
import time
from pathlib import Path
from typing import TypedDict

def dedoublonner(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))

def compter_mots(texte: str) -> dict[str, int]:
    compteur: dict[str, int] = {}
    for mot in texte.lower().split():
        compteur[mot] = compteur.get(mot, 0) + 1
    return compteur

def competences_communes(cv: set[str], offre: set[str]) -> tuple[set[str], set[str]]:
    return cv & offre, offre - cv


def top_n(scores: dict[str, int], n: int) -> list[tuple[str, int]]:
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:n]

def normaliser_competences(brut: list[str]) -> list[str]:
    return [s for m in brut if (s := m.strip().lower())]

class OffreBrute(TypedDict, total=False):
    id: int
    titre: str
    active: bool
    competences: list[str]
    salaire: int


class OffreValidee(TypedDict):
    titre: str
    salaire: int


def index_offres_actives(offres: list[OffreBrute]) -> dict[int, str]:
    return {o["id"]: o["titre"] for o in offres if o.get("active") is True}

def toutes_competences(offres: list[OffreBrute]) -> set[str]:
    return {c.lower() for o in offres for c in o.get("competences", [])}

def moyenne(*notes: float) -> float:
    if not notes:
        raise ValueError("Aucune note fournie")
    return sum(notes) / len(notes)

def construire_url(base: str, **params: str | None) -> str:
    query = "&".join(f"{k}={v}" for k, v in sorted(params.items()) if v is not None)
    return f"{base}?{query}" if query else base

def ajouter_tag(tag: str, tags: list[str] | None = None) -> list[str]:
    if tags is None:
        tags = []
    tags.append(tag)
    return tags

def parse_salaire(texte: str) -> int:
    m = re.fullmatch(r"\s*(\d+(?:\s\d+)*)\s*(?:fcfa)?\s*", texte, re.IGNORECASE)
    if not m:
        raise ValueError(f"Salaire invalide : {texte!r}")
    return int("".join(m.group(1).split()))

class OffreInvalide(Exception):
    pass

def valider_offre(offre: dict[str, object]) -> OffreValidee:
    titre = offre.get("titre")
    if not isinstance(titre, str) or not titre.strip():
        raise OffreInvalide("Titre absent ou vide")
    try:
        salaire = parse_salaire(str(offre.get("salaire", "")))
    except ValueError as e:
        raise OffreInvalide(f"Salaire illisible pour l'offre {titre.strip()!r}") from e
    return {"titre": titre.strip(), "salaire": salaire}

def lire_lignes(chemin: Path) -> list[str]:
    with chemin.open(encoding="utf-8") as f:
        return [ligne for brut in f if (ligne := brut.strip())]

class Chrono:
    def __init__(self) -> None:
        self.duree: float = 0.0
        self._debut: float = 0.0

    def __enter__(self) -> "Chrono":
        self._debut = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        self.duree = time.perf_counter() - self._debut
        return False
