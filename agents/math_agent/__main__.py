import logging

import click

from agents.math_agent.agent import MathAgent
from agents.math_agent.task_manager import AgentTaskManager
from models.agent import AgentCapabilities, AgentCard, AgentSkill
from server.server import A2AServer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option("--host", default="localhost", help="Host to bind the server to")
@click.option("--port", default=10001, help="Port number for the server")
def main(host, port):
    capabilities = AgentCapabilities(streaming=False)

    skill = AgentSkill(
        id="solve_math",
        name="Solve Math",
        description="Solves arithmetic and basic math questions.",
        tags=["math", "arithmetic", "calculation"],
        examples=["What is 45 * 12?", "Calculate 15 percent of 2400"],
    )

    agent_card = AgentCard(
        name="MathAgent",
        description="This agent solves basic math and arithmetic tasks.",
        url=f"http://{host}:{port}/",
        version="1.0.0",
        defaultInputModes=MathAgent.SUPPORTED_CONTENT_TYPES,
        defaultOutputModes=MathAgent.SUPPORTED_CONTENT_TYPES,
        capabilities=capabilities,
        skills=[skill],
    )

    server = A2AServer(
        host=host,
        port=port,
        agent_card=agent_card,
        task_manager=AgentTaskManager(agent=MathAgent()),
    )
    server.start()


if __name__ == "__main__":
    main()
