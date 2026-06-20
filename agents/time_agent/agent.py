import os
import traceback
from datetime import datetime

from dotenv import load_dotenv
from google.adk.agents.llm_agent import LlmAgent
from google.adk.artifacts import InMemoryArtifactService
from google.adk.memory.in_memory_memory_service import InMemoryMemoryService
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

load_dotenv(override=True)


class TimeAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        self._agent = self._build_agent()
        self._user_id = "time_agent_user"
        self._runner = Runner(
            app_name=self._agent.name,
            agent=self._agent,
            artifact_service=InMemoryArtifactService(),
            session_service=InMemorySessionService(),
            memory_service=InMemoryMemoryService(),
        )

    def _build_agent(self) -> LlmAgent:
        return LlmAgent(
            model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
            name="time_agent",
            description="Answers basic date and time questions.",
            instruction=(
                "You are a focused time agent. Answer date and time questions clearly. "
                "When asked for the current time, use the timestamp provided in the user message. "
                "If the request is not time-related, say that it should be delegated to another agent."
            ),
        )

    async def invoke(self, query: str, session_id: str) -> str:
        try:
            session = await self._runner.session_service.get_session(
                app_name=self._agent.name,
                user_id=self._user_id,
                session_id=session_id,
            )

            if session is None:
                session = await self._runner.session_service.create_session(
                    app_name=self._agent.name,
                    user_id=self._user_id,
                    session_id=session_id,
                    state={},
                )

            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            content = types.Content(
                role="user",
                parts=[types.Part.from_text(text=f"Current system timestamp: {timestamp}\n\nUser query: {query}")],
            )

            last_event = None
            async for event in self._runner.run_async(
                user_id=self._user_id,
                session_id=session.id,
                new_message=content,
            ):
                last_event = event

            if not last_event or not last_event.content or not last_event.content.parts:
                return ""

            return "\n".join([part.text for part in last_event.content.parts if part.text])
        except Exception as exc:
            print(f"An error occurred in TimeAgent.invoke: {exc}")
            traceback.print_exc()
            return "Sorry, TimeAgent could not process the request."

    async def stream(self, query: str, session_id: str):
        result = await self.invoke(query, session_id)
        yield {"is_task_complete": True, "content": result}


