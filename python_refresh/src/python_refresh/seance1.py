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

print(normaliser_competences(["  Python ", "", "REACT", "   "]))