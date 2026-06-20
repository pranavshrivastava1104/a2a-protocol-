import os
from time import perf_counter
from uuid import uuid4

from client.client import A2AClient


class CoordinatorAgent:
    SUPPORTED_CONTENT_TYPES = ["text", "text/plain"]

    def __init__(self):
        self.agent_urls = {
            "math": os.getenv("MATH_AGENT_URL", "http://localhost:10001"),
            "time": os.getenv("TIME_AGENT_URL", "http://localhost:10002"),
            "writer": os.getenv("WRITER_AGENT_URL", "http://localhost:10003"),
        }

    async def invoke(self, query: str, session_id: str) -> str:
        route = self._build_route(query)
        trace: list[str] = []
        results: list[str] = []
        current_input = query

        for step_number, target in enumerate(route, start=1):
            reason = self._reason_for_route(query, target)
            discovery = await self._discover_agent(target)

            if not discovery["ok"]:
                trace.append(
                    f"{step_number}. {target.title()}Agent unavailable at "
                    f"{discovery['url']}: {discovery['error']}"
                )
                return self._format_response(trace, f"Cannot continue because {target.title()}Agent is unavailable.")

            if target == "writer" and results:
                current_input = self._build_writer_followup(query, results[-1])

            response = await self._send_to_agent(
                agent_name=target,
                query=current_input,
                session_id=session_id,
                delegated_from="CoordinatorAgent",
                reason=reason,
            )

            trace.append(
                f"{step_number}. Delegated to {discovery['name']} "
                f"({discovery['url']}) | reason: {reason} | "
                f"subtask: {response['task_id']} | {response['elapsed_ms']} ms"
            )
            results.append(response["content"])
            current_input = response["content"]

        final_answer = results[-1] if results else "No specialist agent was selected."
        return self._format_response(trace, final_answer)

    def _format_response(self, trace: list[str], final_answer: str) -> str:
        return "Delegation trace:\n" + "\n".join(trace) + "\n\nFinal answer:\n" + final_answer

    def _build_route(self, query: str) -> list[str]:
        normalized = query.lower()
        wants_math = self._looks_like_math(normalized)
        wants_time = self._looks_like_time(normalized)
        wants_writing = self._looks_like_writing(normalized)

        if wants_math and wants_writing:
            return ["math", "writer"]

        if wants_time and wants_writing:
            return ["time", "writer"]

        if wants_math:
            return ["math"]

        if wants_time:
            return ["time"]

        return ["writer"]

    def _looks_like_math(self, text: str) -> bool:
        math_words = [
            "calculate",
            "math",
            "plus",
            "minus",
            "multiply",
            "divide",
            "percent",
            "percentage",
            "sum",
            "total",
        ]
        math_symbols = ["+", "-", "*", "/", "%", "="]
        return any(word in text for word in math_words) or any(symbol in text for symbol in math_symbols)

    def _looks_like_time(self, text: str) -> bool:
        time_words = [
            "time",
            "date",
            "today",
            "tomorrow",
            "yesterday",
            "clock",
            "day",
        ]
        return any(word in text for word in time_words)

    def _looks_like_writing(self, text: str) -> bool:
        writing_words = [
            "summarize",
            "summary",
            "rewrite",
            "explain",
            "simple",
            "simplify",
            "write",
            "draft",
            "polish",
        ]
        return any(word in text for word in writing_words)

    def _reason_for_route(self, query: str, target: str) -> str:
        if target == "math":
            return "the request contains calculation or arithmetic intent"
        if target == "time":
            return "the request contains date or time intent"
        return "the request needs writing, explanation, rewriting, or general text help"

    def _build_writer_followup(self, original_query: str, previous_result: str) -> str:
        return (
            "Use the specialist result below to answer the original request clearly.\n\n"
            f"Original request:\n{original_query}\n\n"
            f"Specialist result:\n{previous_result}"
        )

    async def _discover_agent(self, agent_name: str) -> dict[str, str | bool]:
        url = self.agent_urls[agent_name]
        client = A2AClient(url=url)

        try:
            health = await client.health()
            agent_card = await client.get_agent_card()
        except Exception as exc:
            return {
                "ok": False,
                "url": url,
                "name": f"{agent_name.title()}Agent",
                "error": str(exc),
            }

        if health.get("status") != "ok":
            return {
                "ok": False,
                "url": url,
                "name": agent_card.name,
                "error": f"health returned {health}",
            }

        return {
            "ok": True,
            "url": url,
            "name": agent_card.name,
            "error": "",
        }

    async def _send_to_agent(
        self,
        agent_name: str,
        query: str,
        session_id: str,
        delegated_from: str,
        reason: str,
    ) -> dict[str, str | int]:
        url = self.agent_urls[agent_name]
        client = A2AClient(url=url)
        subtask_id = uuid4().hex
        payload = {
            "id": subtask_id,
            "sessionId": session_id,
            "message": {
                "role": "user",
                "parts": [{"type": "text", "text": query}],
            },
            "metadata": {
                "delegated_by": delegated_from,
                "target_agent": f"{agent_name.title()}Agent",
                "reason": reason,
                "subtask_id": subtask_id,
            },
        }

        started_at = perf_counter()
        try:
            task = await client.send_task(payload)
        except Exception as exc:
            elapsed_ms = round((perf_counter() - started_at) * 1000)
            return {
                "task_id": subtask_id,
                "elapsed_ms": elapsed_ms,
                "content": f"{agent_name.title()}Agent failed: {exc}",
            }

        elapsed_ms = round((perf_counter() - started_at) * 1000)

        if not task.history:
            content = f"{agent_name.title()}Agent returned no task history."
        elif not task.history[-1].parts:
            content = f"{agent_name.title()}Agent returned an empty response."
        else:
            content = task.history[-1].parts[0].text

        return {
            "task_id": task.id,
            "elapsed_ms": elapsed_ms,
            "content": content,
        }

    async def stream(self, query: str, session_id: str):
        result = await self.invoke(query, session_id)
        yield {"is_task_complete": True, "content": result}
