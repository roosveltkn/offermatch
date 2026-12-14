import re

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

def index_offres_actives(offres: list[dict]) -> dict[int, str]:
    return {o["id"]: o["titre"] for o in offres if o.get("active") is True}

def toutes_competences(offres: list[dict]) -> set[str]:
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
    re.match = re.search(r"(\d+)", texte.replace(" ", ""))
    if not re.match:
        raise ValueError("Aucun salaire trouvé dans le texte")
    return int(re.match.group(1))
print(parse_salaire("Salaire: 3 500 €"))