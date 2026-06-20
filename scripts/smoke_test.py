import asyncio
from uuid import uuid4

from client.client import A2AClient


PROMPTS = [
    "What is 45 * 12?",
    "What time is it?",
    "Rewrite this in simple words: A2A lets agents delegate tasks.",
    "Calculate 15 percent of 2400 and explain it simply.",
]


async def main() -> None:
    client = A2AClient(url="http://localhost:10000")
    session_id = uuid4().hex

    health = await client.health()
    print("Coordinator health:", health)

    card = await client.get_agent_card()
    print("Coordinator card:", card.name, "-", card.description)

    for prompt in PROMPTS:
        print("\n=== Prompt ===")
        print(prompt)

        task = await client.send_task(
            {
                "id": uuid4().hex,
                "sessionId": session_id,
                "message": {
                    "role": "user",
                    "parts": [{"type": "text", "text": prompt}],
                },
            }
        )

        print("\n=== Response ===")
        print(task.history[-1].parts[0].text)


if __name__ == "__main__":
    asyncio.run(main())
