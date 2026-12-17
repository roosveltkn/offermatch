import asyncio
from collections.abc import AsyncIterable, AsyncIterator, Iterable, Iterator

import httpx


def morceaux(texte: str, taille: int) -> Iterator[str]:
    if taille <= 0:
        raise ValueError(f"taille doit être > 0 (reçu : {taille})")
    for i in range(0, len(texte), taille):
        yield texte[i : i + taille]


def lignes_non_vides(lignes: Iterable[str]) -> Iterator[str]:
    return (s for ligne in lignes if (s := ligne.strip()))


async def attendre_et_doubler(x: int, delai: float) -> int:
    await asyncio.sleep(delai)
    return x * 2


async def recuperer_tous(client: httpx.AsyncClient, urls: list[str]) -> list[str]:
    async def recuperer(url: str) -> str:
        reponse = await client.get(url)
        reponse.raise_for_status()
        return reponse.text

    async with asyncio.TaskGroup() as tg:
        taches = [tg.create_task(recuperer(url)) for url in urls]
    return [t.result() for t in taches]


async def streamer(texte: str, taille: int, delai: float = 0.0) -> AsyncIterator[str]:
    for morceau in morceaux(texte, taille):
        await asyncio.sleep(delai)
        yield morceau


async def assembler(flux: AsyncIterable[str]) -> str:
    return "".join([m async for m in flux])
