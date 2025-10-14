from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
from prime_calculator import PrimeCalculator
import os
import asyncio
import aiohttp


app = FastAPI(title="Grid Computing Worker")

SUPERVISOR_URL = os.getenv("SUPERVISOR_URL", "http://supervisor:8080")
WORKER_PORT = int(os.getenv("WORKER_PORT", 8001))
NOME_CONTAINER = os.getenv("NOME_CONTAINER", "worker")

calculator = PrimeCalculator()
worker_id = None


class ExecuteRequest(BaseModel):
    task_id: str
    chunk_id: str
    start: int
    end: int


@app.on_event("startup")
async def startup():
    try:
        worker_url = f"http://{NOME_CONTAINER}:{WORKER_PORT}"
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{SUPERVISOR_URL}/register_worker",
                json={"url": worker_url},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    worker_id = data.get("worker_id")
                    print(f"✅ Worker registrado com ID: {worker_id}")
                else:
                    print(f"❌ Erro ao registrar: {response.status}")
    except Exception as e:
        print(f"❌ Erro de conexão: {e}")
        await asyncio.sleep(5)
        await startup()


@app.post("/execute")
async def execute_task(request: ExecuteRequest):
    try:
        print(f"🔢 Calculando primos de {request.start} a {request.end}")

        primos = calculator.find_primes_in_range(request.start, request.end)

        result = {
            "chunk_id": request.chunk_id,
            "task_id": request.task_id,
            "primos": primos["primos"],
            "quantidade": primos["quantidade"],
            "tempo_calculo": primos["processing_time"],
        }

        print(
            f"✅ Chunk {request.chunk_id} concluído: {len(primos)} primos encontrados"
        )

        await send_result(request.task_id, result)

        return result

    except Exception as e:
        print(f"❌ Erro ao processar: {e}")
        return {"error": str(e)}


async def send_result(task_id: str, result: dict):
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{SUPERVISOR_URL}/result",
                json={"task_id": task_id, "result": result},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status == 200:
                    print(f"📤 Resultado enviado para supervisor")
                else:
                    print(f"❌ Erro ao enviar resultado: {response.status}")
    except Exception as e:
        print(f"❌ Erro ao conectar supervisor: {e}")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=WORKER_PORT)
