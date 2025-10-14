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
    result: str
    primos: list
    quantidade: int
    tempo_calculo: float
    is_benchmark: bool = False


@app.post("/register_worker")
async def register_worker(data: RegisterWorkerRequest):
    worker_id = await manager.register_worker(data.url)
    return {"worker_id": worker_id}


@app.post("/create_task")
async def create_task(data: CreateTaskRequest):
    task_id = await manager.create_task(data.model_dump(), is_benchmark=False)
    return {"task_id": task_id}


@app.post("/create_benchmark_task")
async def create_benchmark_task(data: CreateTaskRequest):
    task_id = await manager.create_task(data.model_dump(), is_benchmark=True)
    return {"task_id": task_id}


@app.post("/result")
async def result(request: ResultRequest):
    result_dict = {
        "chunk_id": request.chunk_id,
        "task_id": request.task_id,
        "primos": request.primos,
        "quantidade": request.quantidade,
        "tempo_calculo": request.tempo_calculo,
    }
    return await manager.process_result(
        request.task_id, result_dict, is_benchmark=request.is_benchmark
    )


@app.get("/status")
async def status():
    return {
        "workers": [
            {"id": w.id[:8], "url": w.url, "available": w.status}
            for w in manager.workers.values()
        ],
        "tasks_distribuidas": len(manager.tasks),
        "tasks_benchmark": len(manager.benchmark_tasks),
    }


@app.post("/run_comparison")
async def run_comparison(data: CreateTaskRequest):
    benchmark_task_id = await manager.create_task(data.model_dump(), is_benchmark=True)
    print(f"✅ Tarefa benchmark criada: {benchmark_task_id[:8]}")
    print("⏳ Aguardando conclusão da tarefa benchmark...")

    while (
        benchmark_task_id in manager.benchmark_tasks
        and manager.benchmark_tasks[benchmark_task_id].status != "completed"
    ):
        await asyncio.sleep(1)

    print(f"✅ Tarefa benchmark concluída!")

    distributed_task_id = await manager.create_task(
        data.model_dump(), is_benchmark=False
    )
    print(f"✅ Tarefa distribuída criada: {distributed_task_id[:8]}")

    print("⏳ Processando ambas as tarefas...")
    print(f"   Benchmark: {benchmark_task_id[:8]}")
    print(f"   Distribuída: {distributed_task_id[:8]}")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
