import logging

import click

from agents.writer_agent.agent import WriterAgent
from agents.writer_agent.task_manager import AgentTaskManager
from models.agent import AgentCapabilities, AgentCard, AgentSkill
from server.server import A2AServer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@click.command()
@click.option("--host", default="localhost", help="Host to bind the server to")
@click.option("--port", default=10003, help="Port number for the server")
def main(host, port):
    capabilities = AgentCapabilities(streaming=False)

    skill = AgentSkill(
        id="write_text",
        name="Write Text",
        description="Summarizes, rewrites, simplifies, and explains text.",
        tags=["writing", "summary", "rewrite"],
        examples=["Summarize this paragraph", "Rewrite this in simple words"],
    )

    agent_card = AgentCard(
        name="WriterAgent",
        description="This agent handles writing, summarization, and rewriting tasks.",
        url=f"http://{host}:{port}/",
        version="1.0.0",
        defaultInputModes=WriterAgent.SUPPORTED_CONTENT_TYPES,
        defaultOutputModes=WriterAgent.SUPPORTED_CONTENT_TYPES,
        capabilities=capabilities,
        skills=[skill],
    )

    server = A2AServer(
        host=host,
        port=port,
        agent_card=agent_card,
        task_manager=AgentTaskManager(agent=WriterAgent()),
    )
    server.start()


if __name__ == "__main__":
    main()
