from fastapi import FastAPI, HTTPException
from typing import Optional
import uvicorn
from .manager import TaskManager
from . import checkpoint

app = FastAPI(title="Grid Computing Supervisor")

manager = TaskManager()


class TaskRequest(BaseModel):
    type: str  # "prime_range", "prime_check", etc.
    data: dict  # {"start": 1000, "end": 2000} ou {"number": 123456789}
    priority: Optional[int] = 5


class WorkerRegistration(BaseModel):
    url: str
    capacity: Optional[int] = 1


@app.on_event("startup")
async def startup_event():
    """Inicializa o supervisor e tenta reconectar com workers conhecidos"""
    await manager.initialize()


@app.post("/register_worker")
async def register_worker(worker: WorkerRegistration):
    """Registra um novo worker no sistema"""
    worker_id = await manager.register_worker(worker.url, worker.capacity)
    return {"worker_id": worker_id, "status": "registered"}


@app.post("/task")
async def create_task(request: TaskRequest):
    """Cria uma nova tarefa no sistema"""
    task_id = await manager.create_task(request.dict())
    return {"task_id": task_id, "status": "created"}


@app.post("/task/{task_id}/assign")
async def assign_task(task_id: str):
    """Atribui uma tarefa a um worker disponível"""
    result = await manager.assign_task(task_id)
    if not result:
        raise HTTPException(
            status_code=404, detail="Task not found or no workers available"
        )
    return result


@app.get("/task/{task_id}")
async def get_task_status(task_id: str):
    """Retorna o status de uma tarefa específica"""
    status = await manager.get_task_status(task_id)
    if not status:
        raise HTTPException(status_code=404, detail="Task not found")
    return status


@app.get("/tasks")
async def get_all_tasks():
    """Retorna todas as tarefas e seus status"""
    return await manager.get_all_tasks()


@app.get("/workers")
async def get_workers_status():
    """Retorna o status de todos os workers"""
    return await manager.get_workers_status()


@app.post("/task/{task_id}/rollback")
async def rollback_task(task_id: str):
    """Faz rollback de uma tarefa a partir do checkpoint"""
    success = await checkpoint.rollback_task(task_id)
    if not success:
        raise HTTPException(status_code=404, detail="Task checkpoint not found")

    # Reassign task after rollback
    await manager.reassign_task(task_id)
    return {"task_id": task_id, "status": "rolled_back"}


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "active_workers": len(manager.workers)}


@app.post("/task/{task_id}/result")
async def receive_result(task_id: str, result: dict):
    """Recebe o resultado de uma tarefa completada por um worker"""
    success = await manager.process_result(task_id, result)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "result_received"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
