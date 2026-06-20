import logging

import click

from agents.coordinator.agent import CoordinatorAgent
from agents.coordinator.task_manager import AgentTaskManager
from models.agent import AgentCapabilities, AgentCard, AgentSkill
from server.server import A2AServer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option("--host", default="localhost", help="Host to bind the server to")
@click.option("--port", default=10000, help="Port number for the server")
def main(host, port):
    capabilities = AgentCapabilities(streaming=False)

    skill = AgentSkill(
        id="coordinate_agents",
        name="Coordinate Agents",
        description="Routes user tasks to specialist A2A agents and returns a combined answer.",
        tags=["coordinator", "routing", "delegation"],
        examples=[
            "What is 45 * 12?",
            "What time is it?",
            "Calculate 15 percent of 2400 and explain it simply.",
        ],
    )

    agent_card = AgentCard(
        name="CoordinatorAgent",
        description="This agent delegates tasks to MathAgent, TimeAgent, and WriterAgent.",
        url=f"http://{host}:{port}/",
        version="1.0.0",
        defaultInputModes=CoordinatorAgent.SUPPORTED_CONTENT_TYPES,
        defaultOutputModes=CoordinatorAgent.SUPPORTED_CONTENT_TYPES,
        capabilities=capabilities,
        skills=[skill],
    )

    server = A2AServer(
        host=host,
        port=port,
        agent_card=agent_card,
        task_manager=AgentTaskManager(agent=CoordinatorAgent()),
    )
    server.start()


if __name__ == "__main__":
    main()
