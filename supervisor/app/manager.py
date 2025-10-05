import uuid
import asyncio
import aiohttp
import random
from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum
from . import checkpoint
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TaskStatus(Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class WorkerStatus(Enum):
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"


class Worker:
    def __init__(self, worker_id: str, url: str, capacity: int = 1):
        self.id = worker_id
        self.url = url
        self.capacity = capacity
        self.current_tasks: List[str] = []
        self.status = WorkerStatus.AVAILABLE
        self.last_heartbeat = datetime.now()
        self.completed_tasks = 0
        self.failed_tasks = 0


class Task:
    def __init__(self, task_id: str, payload: dict):
        self.id = task_id
        self.payload = payload
        self.status = TaskStatus.PENDING
        self.assigned_worker: Optional[str] = None
        self.created_at = datetime.now()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.result = None
        self.retries = 0
        self.max_retries = 3
        self.priority = payload.get("priority", 5)


class TaskManager:
    def __init__(self):
        self.tasks: Dict[str, Task] = {}
        self.workers: Dict[str, Worker] = {}
        self.task_queue: List[str] = []
        self.result_cache: Dict[str, any] = {}
        self.heartbeat_interval = 30  # segundos
        self.task_timeout = 300  # segundos (5 minutos)

    async def initialize(self):
        """Inicializa o manager e inicia tarefas em background"""
        # Inicia monitor de heartbeat
        asyncio.create_task(self._heartbeat_monitor())
        # Inicia redistribuidor de tarefas
        asyncio.create_task(self._task_redistributor())
        logger.info("TaskManager initialized")

    async def register_worker(self, url: str, capacity: int = 1) -> str:
        """Registra um novo worker no sistema"""
        worker_id = str(uuid.uuid4())
        worker = Worker(worker_id, url, capacity)

        # Testa conexão com o worker
        if await self._check_worker_health(worker):
            self.workers[worker_id] = worker
            logger.info(f"Worker {worker_id} registered at {url}")
            # Processa fila de tarefas pendentes
            await self._process_pending_tasks()
            return worker_id
        else:
            raise Exception(f"Cannot connect to worker at {url}")

    async def create_task(self, payload: dict) -> str:
        """Cria uma nova tarefa e adiciona à fila"""
        task_id = str(uuid.uuid4())
        task = Task(task_id, payload)
        self.tasks[task_id] = task
        self.task_queue.append(task_id)

        # Salva checkpoint inicial
        await checkpoint.save_checkpoint(
            task_id,
            {
                "id": task_id,
                "payload": payload,
                "status": task.status.value,
                "created_at": task.created_at.isoformat(),
            },
        )

        logger.info(f"Task {task_id} created: {payload['type']}")

        # Tenta atribuir imediatamente
        await self._process_pending_tasks()

        return task_id

    async def assign_task(self, task_id: str) -> Optional[dict]:
        """Atribui uma tarefa específica a um worker disponível"""
        if task_id not in self.tasks:
            return None

        task = self.tasks[task_id]
        if task.status != TaskStatus.PENDING:
            return {
                "task_id": task_id,
                "status": task.status.value,
                "message": "Task already assigned or completed",
            }

        # Encontra worker disponível
        worker = await self._find_available_worker()
        if not worker:
            return {"task_id": task_id, "status": "no_workers_available"}

        # Atribui tarefa ao worker
        success = await self._assign_to_worker(task, worker)
        if success:
            return {
                "task_id": task_id,
                "worker_id": worker.id,
                "status": "assigned",
                "worker_url": worker.url,
            }

        return None

    async def _find_available_worker(self) -> Optional[Worker]:
        """Encontra um worker disponível com base em carga e capacidade"""
        available_workers = [
            w
            for w in self.workers.values()
            if w.status == WorkerStatus.AVAILABLE and len(w.current_tasks) < w.capacity
        ]

        if not available_workers:
            return None

        # Seleciona worker com menor carga
        return min(available_workers, key=lambda w: len(w.current_tasks))

    async def _assign_to_worker(self, task: Task, worker: Worker) -> bool:
        """Envia tarefa para o worker e atualiza status"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{worker.url}/execute",
                    json={
                        "task_id": task.id,
                        "type": task.payload["type"],
                        "data": task.payload["data"],
                    },
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    if response.status == 200:
                        task.status = TaskStatus.ASSIGNED
                        task.assigned_worker = worker.id
                        task.started_at = datetime.now()
                        worker.current_tasks.append(task.id)
                        if len(worker.current_tasks) >= worker.capacity:
                            worker.status = WorkerStatus.BUSY

                        # Remove da fila
                        if task.id in self.task_queue:
                            self.task_queue.remove(task.id)

                        # Atualiza checkpoint
                        await checkpoint.save_checkpoint(
                            task.id,
                            {
                                "id": task.id,
                                "payload": task.payload,
                                "status": task.status.value,
                                "worker_id": worker.id,
                                "started_at": task.started_at.isoformat(),
                            },
                        )

                        logger.info(f"Task {task.id} assigned to worker {worker.id}")
                        return True

        except Exception as e:
            logger.error(f"Failed to assign task to worker {worker.id}: {e}")
            worker.status = WorkerStatus.OFFLINE

        return False

    async def process_result(self, task_id: str, result: dict) -> bool:
        """Processa o resultado de uma tarefa completada"""
        if task_id not in self.tasks:
            return False

        task = self.tasks[task_id]
        task.status = TaskStatus.COMPLETED
        task.completed_at = datetime.now()
        task.result = result

        # Libera worker
        if task.assigned_worker and task.assigned_worker in self.workers:
            worker = self.workers[task.assigned_worker]
            if task.id in worker.current_tasks:
                worker.current_tasks.remove(task.id)
            worker.completed_tasks += 1
            if len(worker.current_tasks) < worker.capacity:
                worker.status = WorkerStatus.AVAILABLE

        # Cache resultado
        self.result_cache[task_id] = result

        # Atualiza checkpoint final
        await checkpoint.save_checkpoint(
            task_id,
            {
                "id": task.id,
                "payload": task.payload,
                "status": task.status.value,
                "result": result,
                "completed_at": task.completed_at.isoformat(),
            },
        )

        logger.info(f"Task {task_id} completed successfully")

        # Processa próximas tarefas
        await self._process_pending_tasks()

        return True

    async def get_task_status(self, task_id: str) -> Optional[dict]:
        """Retorna o status detalhado de uma tarefa"""
        if task_id not in self.tasks:
            return None

        task = self.tasks[task_id]
        return {
            "id": task.id,
            "status": task.status.value,
            "payload": task.payload,
            "assigned_worker": task.assigned_worker,
            "created_at": task.created_at.isoformat(),
            "started_at": task.started_at.isoformat() if task.started_at else None,
            "completed_at": (
                task.completed_at.isoformat() if task.completed_at else None
            ),
            "result": task.result,
            "retries": task.retries,
        }

    async def get_all_tasks(self) -> dict:
        """Retorna status de todas as tarefas"""
        return {
            "total": len(self.tasks),
            "pending": len(
                [t for t in self.tasks.values() if t.status == TaskStatus.PENDING]
            ),
            "in_progress": len(
                [
                    t
                    for t in self.tasks.values()
                    if t.status in [TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS]
                ]
            ),
            "completed": len(
                [t for t in self.tasks.values() if t.status == TaskStatus.COMPLETED]
            ),
            "failed": len(
                [t for t in self.tasks.values() if t.status == TaskStatus.FAILED]
            ),
            "queue_size": len(self.task_queue),
            "tasks": [await self.get_task_status(tid) for tid in self.tasks],
        }

    async def get_workers_status(self) -> dict:
        """Retorna status de todos os workers"""
        return {
            "total": len(self.workers),
            "available": len(
                [w for w in self.workers.values() if w.status == WorkerStatus.AVAILABLE]
            ),
            "busy": len(
                [w for w in self.workers.values() if w.status == WorkerStatus.BUSY]
            ),
            "offline": len(
                [w for w in self.workers.values() if w.status == WorkerStatus.OFFLINE]
            ),
            "workers": [
                {
                    "id": w.id,
                    "url": w.url,
                    "status": w.status.value,
                    "capacity": w.capacity,
                    "current_tasks": w.current_tasks,
                    "completed_tasks": w.completed_tasks,
                    "failed_tasks": w.failed_tasks,
                    "last_heartbeat": w.last_heartbeat.isoformat(),
                }
                for w in self.workers.values()
            ],
        }

    async def reassign_task(self, task_id: str):
        """Reatribui uma tarefa (usado após rollback ou falha)"""
        if task_id not in self.tasks:
            return False

        task = self.tasks[task_id]
        task.status = TaskStatus.PENDING
        task.assigned_worker = None
        task.retries += 1

        if task.retries > task.max_retries:
            task.status = TaskStatus.FAILED
            logger.error(f"Task {task_id} failed after {task.max_retries} retries")
            return False

        self.task_queue.append(task_id)
        await self._process_pending_tasks()
        return True

    async def _process_pending_tasks(self):
        """Processa tarefas pendentes na fila"""
        if not self.task_queue:
            return

        for task_id in self.task_queue[:]:
            worker = await self._find_available_worker()
            if not worker:
                break

            task = self.tasks[task_id]
            if await self._assign_to_worker(task, worker):
                continue

    async def _check_worker_health(self, worker: Worker) -> bool:
        """Verifica se um worker está online e saudável"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{worker.url}/health", timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    if response.status == 200:
                        worker.last_heartbeat = datetime.now()
                        worker.status = (
                            WorkerStatus.AVAILABLE
                            if len(worker.current_tasks) < worker.capacity
                            else WorkerStatus.BUSY
                        )
                        return True
        except Exception as e:
            logger.warning(f"Worker {worker.id} health check failed: {e}")

        worker.status = WorkerStatus.OFFLINE
        return False

    async def _heartbeat_monitor(self):
        """Monitor de heartbeat para verificar status dos workers"""
        while True:
            await asyncio.sleep(self.heartbeat_interval)
            for worker in self.workers.values():
                is_healthy = await self._check_worker_health(worker)
                if not is_healthy and worker.current_tasks:
                    # Redistribui tarefas do worker offline
                    logger.warning(
                        f"Worker {worker.id} is offline, redistributing tasks"
                    )
                    for task_id in worker.current_tasks[:]:
                        await self.reassign_task(task_id)
                    worker.current_tasks.clear()

    async def _task_redistributor(self):
        """Redistribui tarefas que excederam timeout"""
        while True:
            await asyncio.sleep(60)  # Verifica a cada minuto
            now = datetime.now()

            for task in self.tasks.values():
                if task.status in [TaskStatus.ASSIGNED, TaskStatus.IN_PROGRESS]:
                    if task.started_at:
                        elapsed = (now - task.started_at).total_seconds()
                        if elapsed > self.task_timeout:
                            logger.warning(f"Task {task.id} timeout, redistributing")
                            await self.reassign_task(task.id)
