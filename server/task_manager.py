import asyncio
from abc import ABC, abstractmethod

from models.json_rpc import InternalError
from models.request import GetTaskRequest, GetTaskResponse, SendTaskRequest, SendTaskResponse
from models.task import Task, TaskQueryParams, TaskSendParams, TaskState, TaskStatus


class TaskManager(ABC):
    @abstractmethod
    async def on_send_task(self, request: SendTaskRequest) -> SendTaskResponse:
        pass

    @abstractmethod
    async def on_get_task(self, request: GetTaskRequest) -> GetTaskResponse:
        pass


class InMemoryTaskManager(TaskManager):
    def __init__(self):
        self.tasks: dict[str, Task] = {}
        self.lock = asyncio.Lock()

    async def upsert_task(self, params: TaskSendParams) -> Task:
        async with self.lock:
            task = self.tasks.get(params.id)

            if task is None:
                task = Task(
                    id=params.id,
                    status=TaskStatus(state=TaskState.SUBMITTED),
                    history=[params.message],
                    metadata=params.metadata,
                )
                self.tasks[params.id] = task
            else:
                task.history.append(params.message)
                if params.metadata:
                    existing_metadata = task.metadata or {}
                    existing_metadata.update(params.metadata)
                    task.metadata = existing_metadata

            return task

    async def on_send_task(self, request: SendTaskRequest) -> SendTaskResponse:
        raise NotImplementedError("on_send_task() must be implemented in subclass")

    async def on_get_task(self, request: GetTaskRequest) -> GetTaskResponse:
        async with self.lock:
            query: TaskQueryParams = request.params
            task = self.tasks.get(query.id)

            if not task:
                return GetTaskResponse(
                    id=request.id,
                    error=InternalError(message="Task not found"),
                )

            task_copy = task.model_copy()

            if query.historyLength is not None:
                task_copy.history = task_copy.history[-query.historyLength :]

            return GetTaskResponse(id=request.id, result=task_copy)
