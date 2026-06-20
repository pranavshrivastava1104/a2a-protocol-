import json
import logging
from datetime import datetime, timezone

from fastapi.encoders import jsonable_encoder
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse

from models.agent import AgentCard
from models.json_rpc import InternalError, JSONRPCResponse
from models.request import A2ARequest, SendTaskRequest
from server.task_manager import TaskManager

logger = logging.getLogger(__name__)


def json_serializer(obj):
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serializable")


class A2AServer:
    def __init__(
        self,
        host: str = "0.0.0.0",
        port: int = 5000,
        agent_card: AgentCard | None = None,
        task_manager: TaskManager | None = None,
    ):
        self.host = host
        self.port = port
        self.agent_card = agent_card
        self.task_manager = task_manager

        self.app = Starlette()
        self.app.add_route("/", self._handle_request, methods=["POST"])
        self.app.add_route("/.well-known/agent.json", self._get_agent_card, methods=["GET"])
        self.app.add_route("/health", self._health_check, methods=["GET"])

    def start(self):
        if not self.agent_card or not self.task_manager:
            raise ValueError("Agent card and task manager are required")

        import uvicorn

        uvicorn.run(self.app, host=self.host, port=self.port)

    def _get_agent_card(self, request: Request) -> JSONResponse:
        return JSONResponse(self.agent_card.model_dump(exclude_none=True))

    def _health_check(self, request: Request) -> JSONResponse:
        agent_name = self.agent_card.name if self.agent_card else "unknown"
        return JSONResponse(
            {
                "status": "ok",
                "agent": agent_name,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )

    async def _handle_request(self, request: Request):
        try:
            body = await request.json()
            print("\nIncoming JSON:", json.dumps(body, indent=2))

            json_rpc = A2ARequest.validate_python(body)

            if isinstance(json_rpc, SendTaskRequest):
                result = await self.task_manager.on_send_task(json_rpc)
            else:
                raise ValueError(f"Unsupported A2A method: {type(json_rpc)}")

            return self._create_response(result)

        except Exception as exc:
            logger.error(f"Exception: {exc}")
            return JSONResponse(
                JSONRPCResponse(id=None, error=InternalError(message=str(exc))).model_dump(),
                status_code=400,
            )

    def _create_response(self, result):
        if isinstance(result, JSONRPCResponse):
            return JSONResponse(content=jsonable_encoder(result.model_dump(exclude_none=True)))

        raise ValueError("Invalid response type")
