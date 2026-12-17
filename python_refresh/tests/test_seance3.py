import asyncio
import itertools
import time

import httpx
import pytest

from python_refresh.seance3 import (
    assembler,
    attendre_et_doubler,
    lignes_non_vides,
    morceaux,
    recuperer_tous,
    streamer,
)


def test_morceaux():
    assert list(morceaux("abcdefg", 3)) == ["abc", "def", "g"]
    assert list(morceaux("", 3)) == []


def test_morceaux_taille_invalide():
    with pytest.raises(ValueError):
        list(morceaux("abc", 0))


def test_lignes_non_vides():
    assert list(lignes_non_vides(["  a ", "", "   ", "b"])) == ["a", "b"]


def test_lignes_non_vides_est_paresseux():
    infini = itertools.cycle(["x", ""])
    assert list(itertools.islice(lignes_non_vides(infini), 3)) == ["x", "x", "x"]


def test_attendre_et_doubler():
    assert asyncio.run(attendre_et_doubler(21, 0.01)) == 42


def client_factice(delai: float = 0.2) -> httpx.AsyncClient:
    async def handler(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(delai)
        if request.url.path == "/erreur":
            return httpx.Response(500)
        return httpx.Response(200, text=request.url.path)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url="https://test")


def test_recuperer_tous_garde_l_ordre():
    async def scenario() -> list[str]:
        async with client_factice(0.01) as client:
            return await recuperer_tous(client, ["/c", "/a", "/b"])

    assert asyncio.run(scenario()) == ["/c", "/a", "/b"]


def test_recuperer_tous_en_parallele():
    async def scenario() -> list[str]:
        async with client_factice(0.2) as client:
            return await recuperer_tous(client, ["/1", "/2", "/3"])

    debut = time.perf_counter()
    asyncio.run(scenario())
    assert time.perf_counter() - debut < 0.45  # en série : 0.6 s


def test_recuperer_tous_erreur_http():
    async def scenario() -> list[str]:
        async with client_factice(0.01) as client:
            return await recuperer_tous(client, ["/ok", "/erreur"])

    with pytest.raises(ExceptionGroup) as exc:
        asyncio.run(scenario())
    assert exc.group_contains(httpx.HTTPStatusError)


def test_streamer_morceau_par_morceau():
    async def scenario() -> list[str]:
        return [m async for m in streamer("Bonjour le monde", 5)]

    assert asyncio.run(scenario()) == ["Bonjo", "ur le", " mond", "e"]


def test_assembler():
    assert asyncio.run(assembler(streamer("Bonjour le monde", 4))) == "Bonjour le monde"
