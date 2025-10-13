from fastapi import FastAPI
from .manager import TaskManager
from . import checkpoint

app = FastAPI(title="Grid Computing Supervisor")

manager = TaskManager()


@app.post("/register_worker")
async def register_worker(data: dict):
    worker_id = await manager.register_worker(data["url"])
    return {"worker_id": worker_id}


@app.post("/create_task")
async def create_task(data: dict):
    task_id = await manager.create_task(data)
    return {"task_id": task_id}


@app.post("/result/{task_id}")
async def result(task_id: str, data: dict):
    return await manager.process_result(task_id, data)


@app.get("/status")
async def status():
    return {
        "workers": [
            {"id": w.id, "url": w.url, "available": w.available}
            for w in manager.workers.values()
        ],
        "tasks": [
            {
                "id": t.id,
                "status": t.status,
                "worker_id": t.worker_id,
                "result": t.result,
            }
            for t in manager.tasks.values()
        ],
    }

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
