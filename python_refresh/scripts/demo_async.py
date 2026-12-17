import asyncio
import time

import httpx

from python_refresh.seance3 import recuperer_tous, streamer

URLS = [
    "https://httpbin.org/uuid",
    "https://api.github.com/zen",
    "https://httpbin.org/user-agent",
]


async def main() -> None:
    async with httpx.AsyncClient(timeout=10) as client:
        debut = time.perf_counter()
        reponses = await recuperer_tous(client, URLS)
        print(f"{len(URLS)} requêtes en parallèle : {time.perf_counter() - debut:.2f}s")
        for url, texte in zip(URLS, reponses):
            print(f"- {url} -> {texte.strip()[:60]!r}")

    print()
    async for m in streamer("Ce texte s'écrit au fil de l'eau, comme une réponse de LLM.", 4, delai=0.05):
        print(m, end="", flush=True)
    print()


if __name__ == "__main__":
    asyncio.run(main())
