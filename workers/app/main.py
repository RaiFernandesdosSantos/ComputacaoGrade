from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
import uvicorn
import asyncio
import aiohttp
from typing import Optional, Dict, Any
import os
import logging
from .prime_calculator import PrimeCalculator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Grid Computing Worker")

# Configurações do worker
SUPERVISOR_URL = os.getenv("SUPERVISOR_URL", "http://supervisor:8000")
WORKER_PORT = int(os.getenv("WORKER_PORT", 8001))
WORKER_CAPACITY = int(os.getenv("WORKER_CAPACITY", 2))


# Estado do worker
class WorkerState:
    def __init__(self):
        self.current_tasks: Dict[str, Dict[str, Any]] = {}
        self.completed_tasks = 0
        self.failed_tasks = 0
        self.is_registered = False
        self.worker_id: Optional[str] = None
        self.calculator = PrimeCalculator()


worker_state = WorkerState()


class TaskRequest(BaseModel):
    task_id: str
    type: str
    data: dict


class TaskResult(BaseModel):
    task_id: str
    status: str
    result: Optional[dict] = None
    error: Optional[str] = None


@app.on_event("startup")
async def startup_event():
    """Registra o worker no supervisor ao iniciar"""
    await register_with_supervisor()


async def register_with_supervisor():
    """Registra este worker com o supervisor"""
    try:
        worker_url = f"http://worker:{WORKER_PORT}"

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{SUPERVISOR_URL}/register_worker",
                json={"url": worker_url, "capacity": WORKER_CAPACITY},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    worker_state.worker_id = data.get("worker_id")
                    worker_state.is_registered = True
                    logger.info(f"Worker registered with ID: {worker_state.worker_id}")
                else:
                    logger.error(
                        f"Failed to register with supervisor: {response.status}"
                    )

    except Exception as e:
        logger.error(f"Failed to register with supervisor: {e}")
        # Tenta novamente após 5 segundos
        await asyncio.sleep(5)
        await register_with_supervisor()


@app.get("/health")
async def health_check():
    """Health check endpoint para o supervisor"""
    return {
        "status": "healthy",
        "current_tasks": len(worker_state.current_tasks),
        "capacity": WORKER_CAPACITY,
        "completed_tasks": worker_state.completed_tasks,
        "failed_tasks": worker_state.failed_tasks,
    }


@app.post("/execute")
async def execute_task(request: TaskRequest, background_tasks: BackgroundTasks):
    """Executa uma tarefa enviada pelo supervisor"""

    # Verifica capacidade
    if len(worker_state.current_tasks) >= WORKER_CAPACITY:
        raise HTTPException(status_code=503, detail="Worker at full capacity")

    # Adiciona tarefa ao estado
    worker_state.current_tasks[request.task_id] = {
        "type": request.type,
        "data": request.data,
        "status": "processing",
    }

    # Executa tarefa em background
    background_tasks.add_task(process_task, request.task_id, request.type, request.data)

    return {"task_id": request.task_id, "status": "accepted"}


async def process_task(task_id: str, task_type: str, data: dict):
    """Processa a tarefa de forma assíncrona"""
    try:
        logger.info(f"Processing task {task_id} of type {task_type}")

        result = None

        if task_type == "prime_range":
            # Encontra primos em um intervalo
            start = data.get("start", 1)
            end = data.get("end", 100)
            result = await asyncio.to_thread(
                worker_state.calculator.find_primes_in_range, start, end
            )

        elif task_type == "prime_check":
            # Verifica se um número é primo
            number = data.get("number")
            is_prime = await asyncio.to_thread(worker_state.calculator.is_prime, number)
            result = {"number": number, "is_prime": is_prime}

        elif task_type == "prime_factorization":
            # Fatora um número em primos
            number = data.get("number")
            factors = await asyncio.to_thread(
                worker_state.calculator.prime_factorization, number
            )
            result = {"number": number, "factors": factors}

        elif task_type == "nth_prime":
            # Encontra o n-ésimo número primo
            n = data.get("n", 10)
            prime = await asyncio.to_thread(worker_state.calculator.find_nth_prime, n)
            result = {"n": n, "prime": prime}

        else:
            raise ValueError(f"Unknown task type: {task_type}")

        # Marca como completa
        worker_state.current_tasks[task_id]["status"] = "completed"
        worker_state.completed_tasks += 1

        # Envia resultado para o supervisor
        await send_result_to_supervisor(task_id, "completed", result)

        # Remove da lista de tarefas atuais
        del worker_state.current_tasks[task_id]

        logger.info(f"Task {task_id} completed successfully")

    except Exception as e:
        logger.error(f"Task {task_id} failed: {e}")
        worker_state.failed_tasks += 1

        # Marca como falhada
        if task_id in worker_state.current_tasks:
            worker_state.current_tasks[task_id]["status"] = "failed"

        # Envia erro para o supervisor
        await send_result_to_supervisor(task_id, "failed", None, str(e))

        # Remove da lista de tarefas atuais
        if task_id in worker_state.current_tasks:
            del worker_state.current_tasks[task_id]


async def send_result_to_supervisor(
    task_id: str,
    status: str,
    result: Optional[dict] = None,
    error: Optional[str] = None,
):
    """Envia o resultado da tarefa de volta para o supervisor"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{SUPERVISOR_URL}/task/{task_id}/result",
                json={
                    "status": status,
                    "result": result,
                    "error": error,
                    "worker_id": worker_state.worker_id,
                },
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status == 200:
                    logger.info(f"Result for task {task_id} sent to supervisor")
                else:
                    logger.error(
                        f"Failed to send result to supervisor: {response.status}"
                    )

    except Exception as e:
        logger.error(f"Failed to send result to supervisor: {e}")


@app.get("/status")
async def get_status():
    """Retorna o status detalhado do worker"""
    return {
        "worker_id": worker_state.worker_id,
        "is_registered": worker_state.is_registered,
        "current_load": len(worker_state.current_tasks),
        "capacity": WORKER_CAPACITY,
        "utilization": (len(worker_state.current_tasks) / WORKER_CAPACITY) * 100,
        "completed_tasks": worker_state.completed_tasks,
        "failed_tasks": worker_state.failed_tasks,
        "current_tasks": list(worker_state.current_tasks.keys()),
        "task_details": worker_state.current_tasks,
    }


@app.post("/stop_task/{task_id}")
async def stop_task(task_id: str):
    """Para a execução de uma tarefa específica"""
    if task_id in worker_state.current_tasks:
        # Aqui você poderia implementar lógica para cancelar a tarefa
        del worker_state.current_tasks[task_id]
        return {"status": "stopped", "task_id": task_id}
    else:
        raise HTTPException(status_code=404, detail="Task not found")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=WORKER_PORT)
