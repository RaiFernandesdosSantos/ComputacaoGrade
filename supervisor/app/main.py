from fastapi import FastAPI
from manager import TaskManager
from pydantic import BaseModel
import checkpoint
import uvicorn

app = FastAPI(title="Grid Computing Supervisor")

manager = TaskManager()


class RegisterWorkerRequest(BaseModel):
    url: str


class CreateTaskRequest(BaseModel):
    start: int
    end: int


class ResultRequest(BaseModel):
    task_id: str
    result: str


@app.post("/register_worker")
async def register_worker(data: RegisterWorkerRequest):
    worker_id = await manager.register_worker(data.url)
    return {"worker_id": worker_id}


@app.post("/create_task")
async def create_task(data: CreateTaskRequest):
    task_id = await manager.create_task(data.model_dump())
    return {"task_id": task_id}


@app.post("/result")
async def result(request: ResultRequest):
    return await manager.process_result(request.task_id, request.result)


@app.get("/status")
async def status():
    return {
        "workers": [
            {"id": w.id, "url": w.url, "status": w.status}
            for w in manager.workers.values()
        ],
        "tasks": [
            {
                "id": t.id,
                "status": t.status,
                "assigned_worker": t.assigned_worker,
                "result": t.result,
            }
            for t in manager.tasks.values()
        ],
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
