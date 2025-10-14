import uuid
import aiohttp
from typing import Dict, Optional, List
import checkpoint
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
        self.result: Optional[dict] = None
        self.subtasks: List[dict] = []

    def to_dict(self):
        return {
            "id": self.id,
            "data": self.data,
            "status": self.status,
            "assigned_worker": self.assigned_worker,
            "result": self.result,
            "subtasks": self.subtasks,
        }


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

        num_workers = len([w for w in self.workers.values() if w.status])
        if num_workers == 0:
            print("⚠️ Nenhum worker disponível!")
            return task_id

        chunks = self.divide_task_into_chunks(data["start"], data["end"], num_workers)
        task.subtasks = chunks
        print(f"📦 Tarefa dividida em {len(chunks)} chunks")

        checkpoint.save_checkpoint(task_id, task.to_dict())

        await self.assign_task(task_id)
        return task_id

    async def assign_task(self, task_id: str):
        saved_data = checkpoint.load_checkpoint(task_id)
        if saved_data:
            self.tasks[task_id] = saved_data

        task = self.tasks[task_id]
        available = [w for w in self.workers.values() if w.status]

        if not available:
            print("⚠️ Nenhum worker disponível no momento.")
            return

        for i, chunk in enumerate(task.subtasks):
            worker = available[i]
            worker.status = False

            print(f"🚀 Chunk {chunk['chunk_id']} atribuído ao worker {worker.id}")
            print(f"   Range: {chunk['start']} - {chunk['end']}")

            # Aqui você enviaria para o worker via HTTP
            await self.send_chunk_to_worker(worker, task_id, chunk)

        task.status = "assigned"
        checkpoint.save_checkpoint(task_id, task.to_dict())

    def divide_task_into_chunks(
        self, start: int, end: int, num_chunks: int
    ) -> List[dict]:
        """Divide uma tarefa em chunks (pedaços) para distribuir entre workers"""
        if num_chunks <= 0:
            num_chunks = 1

        range_size = end - start + 1
        chunk_size = range_size // num_chunks

        chunks = []
        for i in range(num_chunks):
            chunk_start = start + (i * chunk_size)
            # O último chunk pega todos os números restantes
            chunk_end = end if i == num_chunks - 1 else chunk_start + chunk_size - 1

            chunks.append(
                {"chunk_id": f"chunk-{i}", "start": chunk_start, "end": chunk_end}
            )

        return chunks

    async def send_chunk_to_worker(self, worker: Worker, task_id: str, chunk: dict):
        """Envia um chunk de tarefa para um worker específico"""
        payload = {
            "task_id": task_id,
            "chunk_id": chunk["chunk_id"],
            "start": chunk["start"],
            "end": chunk["end"],
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{worker.url}/execute",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        print(f"✅ Worker {worker.id} recebeu o chunk: {result}")
                    else:
                        print(
                            f"❌ Erro ao enviar para {worker.url}: Status {response.status}"
                        )
        except Exception as e:
            print(f"❌ Erro ao conectar com worker {worker.id}: {e}")
            worker.status = True

    async def process_result(self, task_id: str, result: dict):
        task = self.tasks.get(task_id)
        if not task:
            return {"error": "Tarefa não encontrada"}

        task.result = result
        task.status = "completed"

        worker = self.workers.get(task.assigned_worker)
        if worker:
            worker.status = True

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
