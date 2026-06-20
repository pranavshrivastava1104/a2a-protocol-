# A2A Samples

This project follows the same core logic as the `version_2_adk_agent` sample:

1. A client creates a JSON-RPC `tasks/send` request.
2. The A2A server validates the request.
3. The server delegates task execution to an agent-specific task manager.
4. The task manager stores task history in memory.
5. The task manager calls the agent's `invoke(query, session_id)` method.
6. The server returns the completed task as a JSON-RPC response.

## Phase 1

Phase 1 contains the reusable A2A foundation:

- `models/` for JSON-RPC, task, request, and agent-card schemas
- `server/` for the Starlette A2A server and base task manager
- `client/` for the async A2A client
- `app/cmd/` for the interactive CLI client

## Phase 2

Phase 2 adds three Google ADK specialist agents. Each one follows the same repo pattern:

```text
agents/<agent_name>/
├── __main__.py
├── agent.py
└── task_manager.py
```

Agents:

- `MathAgent` on port `10001`
- `TimeAgent` on port `10002`
- `WriterAgent` on port `10003`

## Phase 3

Phase 3 adds `CoordinatorAgent` on port `10000`.

The coordinator receives the user task, chooses the specialist agent, sends an A2A `tasks/send` request to that specialist, then returns a final response with a delegation trace.

Default routing:

- Math intent -> `MathAgent`
- Time/date intent -> `TimeAgent`
- Writing/explanation intent -> `WriterAgent`
- Math + explanation intent -> `MathAgent`, then `WriterAgent`
- Time + explanation intent -> `TimeAgent`, then `WriterAgent`

## Phase 4

Phase 4 adds debugging and validation features:

- `GET /health` on every A2A server
- coordinator checks specialist health before delegation
- coordinator reads each specialist's `/.well-known/agent.json` before sending work
- delegation trace includes target URL, subtask id, reason, and response time
- task metadata is preserved on in-memory tasks
- `scripts/smoke_test.py` runs repeatable end-to-end prompts through the coordinator

## Run

Set your Google API key in `.env` or your shell:

```bash
GOOGLE_API_KEY=your_key_here
```

Run each server from this directory in its own terminal:

```bash
python -m agents.math_agent
python -m agents.time_agent
python -m agents.writer_agent
python -m agents.coordinator
```

Talk only to the coordinator:

```bash
python -m app.cmd.cmd --agent http://localhost:10000 --history
```

Run the smoke test after all four servers are running:

```bash
python scripts/smoke_test.py
```

Example prompts:

```text
What is 45 * 12?
What time is it?
Rewrite this in simple words: A2A lets agents delegate tasks.
Calculate 15 percent of 2400 and explain it simply.
```
