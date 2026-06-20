import logging

import click

from agents.time_agent.agent import TimeAgent
from agents.time_agent.task_manager import AgentTaskManager
from models.agent import AgentCapabilities, AgentCard, AgentSkill
from server.server import A2AServer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option("--host", default="localhost", help="Host to bind the server to")
@click.option("--port", default=10002, help="Port number for the server")
def main(host, port):
    capabilities = AgentCapabilities(streaming=False)

    skill = AgentSkill(
        id="answer_time",
        name="Answer Time",
        description="Answers basic date and time questions.",
        tags=["time", "date", "clock"],
        examples=["What time is it?", "What is today's date?"],
    )

    agent_card = AgentCard(
        name="TimeAgent",
        description="This agent answers basic date and time tasks.",
        url=f"http://{host}:{port}/",
        version="1.0.0",
        defaultInputModes=TimeAgent.SUPPORTED_CONTENT_TYPES,
        defaultOutputModes=TimeAgent.SUPPORTED_CONTENT_TYPES,
        capabilities=capabilities,
        skills=[skill],
    )

    server = A2AServer(
        host=host,
        port=port,
        agent_card=agent_card,
        task_manager=AgentTaskManager(agent=TimeAgent()),
    )
    server.start()


if __name__ == "__main__":
    main()
