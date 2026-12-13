def dedoublonner(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))

def compter_mots(texte: str) -> dict[str, int]:
    compteur: dict[str, int] = {}
    for mot in texte.lower().split():
        compteur[mot] = compteur.get(mot, 0) + 1
    return compteur

print(compter_mots("Python python FastAPI"))