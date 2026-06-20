import json
from typing import Any
from uuid import uuid4

import httpx

from models.agent import AgentCard
from models.json_rpc import JSONRPCRequest
from models.request import GetTaskRequest, SendTaskRequest
from models.task import Task, TaskSendParams


class A2AClientHTTPError(Exception):
    pass


class A2AClientJSONError(Exception):
    pass


class A2AClient:
    def __init__(self, agent_card: AgentCard | None = None, url: str | None = None):
        if agent_card:
            self.url = agent_card.url
        elif url:
            self.url = url.rstrip("/")
        else:
            raise ValueError("Must provide either agent_card or url")

    async def get_agent_card(self) -> AgentCard:
        response = await self._get("/.well-known/agent.json")
        return AgentCard(**response)

    async def health(self) -> dict[str, Any]:
        return await self._get("/health")

    async def send_task(self, payload: dict[str, Any]) -> Task:
        request = SendTaskRequest(
            id=uuid4().hex,
            params=TaskSendParams(**payload),
        )

        print("\nSending JSON-RPC request:")
        print(json.dumps(request.model_dump(), indent=2))

        response = await self._send_request(request)
        return Task(**response["result"])

    async def get_task(self, payload: dict[str, Any]) -> Task:
        request = GetTaskRequest(params=payload)
        response = await self._send_request(request)
        return Task(**response["result"])

    async def _get(self, path: str) -> dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(f"{self.url}{path}", timeout=10)
                response.raise_for_status()
                return response.json()
            except httpx.HTTPStatusError as exc:
                raise A2AClientHTTPError(exc.response.status_code, str(exc)) from exc
            except json.JSONDecodeError as exc:
                raise A2AClientJSONError(str(exc)) from exc

    async def _send_request(self, request: JSONRPCRequest) -> dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.url,
                    json=request.model_dump(),
                    timeout=30,
                )
                response.raise_for_status()
                return response.json()

            except httpx.HTTPStatusError as exc:
                raise A2AClientHTTPError(exc.response.status_code, str(exc)) from exc

            except json.JSONDecodeError as exc:
                raise A2AClientJSONError(str(exc)) from exc
