from fastapi import FastAPI
from manager import TaskManager
from pydantic import BaseModel
import uvicorn
import asyncio

app = FastAPI(title="Grid Computing Supervisor")
manager = TaskManager()


class RegisterWorkerRequest(BaseModel):
    url: str


class CreateTaskRequest(BaseModel):
    start: int
    end: int


class ResultRequest(BaseModel):
    task_id: str
    chunk_id: str
    result: str
    primos: list
    quantidade: int
    tempo_calculo: float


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
    result_dict = {
        "task_id": request.task_id,
        "chunk_id": request.chunk_id,
        "primos": request.primos,
        "quantidade": request.quantidade,
        "tempo_calculo": request.tempo_calculo,
    }
    return await manager.process_result(result_dict["task_id"], result_dict)


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
