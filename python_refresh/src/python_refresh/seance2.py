from dataclasses import dataclass
from typing import Literal, NotRequired, Protocol, TypedDict

from pydantic import BaseModel, Field, field_validator

from python_refresh.seance1 import dedoublonner, normaliser_competences


def premier[T](items: list[T]) -> T | None:
    if not items:
        return None
    return items[0]

class OffreDict(TypedDict):
    id: int
    titre: str
    competences: list[str]
    salaire: NotRequired[int]

def resume_offre(offre: OffreDict) -> str:
    titre = offre["titre"]
    competences_count = len(offre["competences"])
    salaire = offre.get("salaire")

    if salaire is not None:
        return f"{titre} ({competences_count} compétence{'s' if competences_count > 1 else ''}, {salaire} FCFA)"
    else:
        return f"{titre} ({competences_count} compétence{'s' if competences_count > 1 else ''})"
    
class Scoreur(Protocol):
    def score(self, cv: str, offre: str) -> float: ...


class ScoreurMotsCommuns:
    def score(self, cv: str, offre: str) -> float:
        mots_offre = set(offre.lower().split())
        if not mots_offre:
            return 0.0
        mots_cv = set(cv.lower().split())
        return len(mots_offre & mots_cv) / len(mots_offre)


def meilleure_offre(scoreur: Scoreur, cv: str, offres: list[str]) -> str:
    if not offres:
        raise ValueError("La liste d'offres est vide")
    return max(offres, key=lambda offre: scoreur.score(cv, offre))


@dataclass(frozen=True, slots=True)
class Competence:
    nom: str
    niveau: int = 1

    def __post_init__(self) -> None:
        if not 1 <= self.niveau <= 5:
            raise ValueError(f"Le niveau doit être entre 1 et 5 (reçu : {self.niveau})")


class MatchReport(BaseModel):
    score: int = Field(ge=0, le=100)
    competences_communes: list[str]
    competences_manquantes: list[str] = Field(default_factory=list)
    resume: str = Field(min_length=1)
    recommandation: Literal["postuler", "a_travailler", "passer"]

    @field_validator("competences_communes", "competences_manquantes")
    @classmethod
    def _nettoyer_competences(cls, valeurs: list[str]) -> list[str]:
        return dedoublonner(normaliser_competences(valeurs))

