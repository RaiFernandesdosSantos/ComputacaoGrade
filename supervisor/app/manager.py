import uuid
import aiohttp
from typing import Dict, Optional
from . import checkpoint
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class Worker:
    def __init__(self, worker_id: str, url: str):
        self.id = worker_id
        self.url = url
        self.status = True


class Task:
    def __init__(self, task_id: str, data: dict):
        self.id = task_id
        self.data = data
        self.status = "pending"
        self.assigned_worker: Optional[str] = None
        self.result = Optional[dict] = None


class TaskManager:
    def __init__(self):
        self.workers: Dict[str, Worker] = {}
        self.tasks: Dict[str, Task] = {}

    async def register_worker(self, url: str) -> str:
        worker_id = str(uuid.uuid4())
        self.workers[worker_id] = Worker(worker_id, url)
        print(f"✅ Worker registrado: {url}")
        return worker_id

    async def create_task(self, data: dict) -> str:
        task_id = str(uuid.uuid4())
        task = Task(task_id, data)
        self.tasks[task_id] = task
        print(f"📝 Nova tarefa criada: {task_id}")
        await self.assign_task(task_id)
        checkpoint.save_checkpoint(task_id, self.tasks[task_id])
        return task_id

    async def assign_task(self, task_id: str):
        saved_data = checkpoint.load_checkpoint(task_id)
        if saved_data:
            self.tasks[task_id] = saved_data
        
        task = self.tasks[task_id]
        available = [w for w in self.workers.values() if w.available]

        if not available:
            print("⚠️ Nenhum worker disponível no momento.")
            return
                
        worker = available[0]
        worker.available = False
        task.worker_id = worker.id
        task.status = "assigned"

        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(f"{worker.url}/execute", json={"task_id": task.id, "data": task.data}) as resp:
                    if resp.status == 200:
                        print(f"🚀 Tarefa {task.id} enviada para {worker.url}")
                    else:
                        print(f"❌ Erro ao enviar tarefa para {worker.url}")
            except Exception as e:
                print(f"Erro: {e}")
                worker.available = True

    async def process_result(self, task_id: str, result: dict):
        task = self.tasks.get(task_id)
        if not task:
            return {"error": "Tarefa não encontrada"}

        task.result = result
        task.status = "completed"

        worker = self.workers.get(task.worker_id)
        if worker:
            worker.available = True

        print(f"✅ Resultado recebido da tarefa {task_id}")
        return {"status": "ok"}
    
    async def reassign_task(self, task_id: str) -> bool:
        """Caso um worker falhe, tarefa pode ser reassinada"""
        if task_id not in self.tasks:
            return False

        saved_data = checkpoint.load_checkpoint(task_id)
        if saved_data:
            self.tasks[task_id] = saved_data
            self.tasks[task_id]["status"] = "pending"
            self.tasks[task_id].pop("worker", None)
            return True

        return False