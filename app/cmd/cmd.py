from uuid import uuid4

import asyncclick as click

from client.client import A2AClient
from models.task import Task


@click.command()
@click.option("--agent", default="http://localhost:10000", help="Base URL of the A2A agent server")
@click.option("--session", default=0, help="Session ID, use 0 to generate a new one")
@click.option("--history", is_flag=True, help="Print full task history")
async def cli(agent: str, session: str, history: bool):
    client = A2AClient(url=agent)
    session_id = uuid4().hex if str(session) == "0" else str(session)

    while True:
        prompt = await click.prompt("\nWhat do you want to send to the agent? Type ':q' to exit")

        if prompt.strip().lower() in [":q", "quit", "exit"]:
            break

        payload = {
            "id": uuid4().hex,
            "sessionId": session_id,
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": prompt}],
            },
        }

        try:
            task: Task = await client.send_task(payload)

            if task.history and len(task.history) > 1:
                reply = task.history[-1]
                print("\nAgent says:", reply.parts[0].text)
            else:
                print("\nNo response received.")

            if history:
                print("\n========= Conversation History =========")
                for msg in task.history:
                    print(f"[{msg.role}] {msg.parts[0].text}")

        except Exception as exc:
            print(f"\nError while sending task: {exc}")


if __name__ == "__main__":
    cli(_anyio_backend="asyncio")
