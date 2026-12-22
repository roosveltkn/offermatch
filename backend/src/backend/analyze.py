"""Analyse CV / offre : prompt versionné + sortie structurée validée par Pydantic.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Self

import anthropic
from anthropic.types import MessageParam
from pydantic import BaseModel, Field, ValidationError, model_validator

from backend.chat import texte_reponse


class Competence(BaseModel):
    nom: str
    present_dans_cv: bool
    preuve: str = Field(description="Courte citation du CV, ou chaîne vide si absente")

    @model_validator(mode="after")
    def preuve_si_present(self) -> Self:
        """Une compétence marquée présente doit venir avec une citation du CV."""
        if self.present_dans_cv and not self.preuve.strip():
            raise ValueError(f"'{self.nom}' est marquée présente sans preuve citée du CV")
        return self


class MatchReport(BaseModel):
    score: int = Field(ge=0, le=100)
    verdict: Literal["fort", "moyen", "faible"]
    competences: list[Competence] = Field(min_length=1)
    points_forts: list[str]
    lacunes: list[str]
    resume: str

    @model_validator(mode="after")
    def verdict_coherent(self) -> Self:
        """Le verdict suit le barème : >= 70 fort, 40-69 moyen, < 40 faible."""
        attendu = "fort" if self.score >= 70 else "moyen" if self.score >= 40 else "faible"
        if self.verdict != attendu:
            raise ValueError(
                f"verdict '{self.verdict}' incohérent avec score {self.score} (attendu '{attendu}')"
            )
        return self


@dataclass
class Analyse:
    rapport: MatchReport
    tokens_entree: int  # cumulés sur toutes les tentatives
    tokens_sortie: int
    tentatives: int  # 1 ou 2


class AnalyseEchouee(Exception):
    """Réponse tronquée, ou JSON toujours invalide après la relance."""


def charger_prompt(chemin: Path) -> str:
    """Lit le prompt et remplace {{SCHEMA}} par le schéma JSON de MatchReport."""
    texte = chemin.read_text(encoding="utf-8")
    schema = json.dumps(MatchReport.model_json_schema(), ensure_ascii=False, indent=2)
    return texte.replace("{{SCHEMA}}", schema)


def construire_message(cv: str, offre: str) -> str:
    """Message utilisateur : le CV et l'offre, chacun dans sa balise XML."""
    return f"<cv>\n{cv.strip()}\n</cv>\n\n<offre>\n{offre.strip()}\n</offre>"


def extraire_json(texte: str) -> str:
    """Le morceau entre la première { et la dernière } (enlève ```json et le texte autour)."""
    debut, fin = texte.find("{"), texte.rfind("}")
    if debut == -1 or fin < debut:
        return texte
    return texte[debut : fin + 1]


def analyze(
    client: anthropic.Anthropic,
    modele: str,
    system: str,
    cv: str,
    offre: str,
    max_tokens: int = 2048,
    contraindre: bool = True,
) -> Analyse:
    """Analyse une paire CV / offre et renvoie un MatchReport validé.

    Une seule relance si la validation échoue. Lève AnalyseEchouee si la réponse
    est tronquée ou toujours invalide. Les erreurs de l'API remontent telles quelles.
    """
    messages: list[MessageParam] = [{"role": "user", "content": construire_message(cv, offre)}]
    entree = sortie = 0
    for tentative in (1, 2):
        if contraindre:
            reponse = client.messages.create(
                model=modele,
                max_tokens=max_tokens,
                system=system,
                messages=messages,
                output_config={
                    "format": {"type": "json_schema", "schema": anthropic.transform_schema(MatchReport)}
                },
            )
        else:
            reponse = client.messages.create(
                model=modele, max_tokens=max_tokens, system=system, messages=messages
            )
        entree += reponse.usage.input_tokens
        sortie += reponse.usage.output_tokens
        if reponse.stop_reason == "max_tokens":
            raise AnalyseEchouee("Réponse tronquée (max_tokens) : augmente max_tokens.")
        texte = texte_reponse(reponse)
        try:
            rapport = MatchReport.model_validate_json(extraire_json(texte))
        except ValidationError as e:
            if tentative == 2:
                raise AnalyseEchouee(f"JSON invalide après relance : {e}") from e
            messages.append({"role": "assistant", "content": texte})
            messages.append(
                {
                    "role": "user",
                    "content": f"Ta réponse ne respecte pas le schéma :\n{e}\n"
                    "Renvoie uniquement l'objet JSON corrigé, sans texte autour.",
                }
            )
            continue
        return Analyse(rapport, entree, sortie, tentative)
    raise AssertionError("inatteignable")
