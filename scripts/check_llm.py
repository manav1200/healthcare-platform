import asyncio

from libs.common.llm import get_llm


async def main() -> None:
    llm = get_llm()
    print("CHAT:", await llm.chat([{"role": "user", "content": "Say hello in one sentence."}]))
    vectors = await llm.embed(["chest pain", "myocardial infarction"])
    print("EMBED: got", len(vectors), "vectors of size", len(vectors[0]))


asyncio.run(main())
