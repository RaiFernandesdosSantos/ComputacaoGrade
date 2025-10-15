import uuid
import aiohttp
from typing import Dict, Optional, List
import time


class Worker:
    def __init__(self, worker_id: str, url: str):
        self.id = worker_id
        self.url = url
        self.status = True


class Task:
    def __init__(
        self,
        task_id: str,
        data: dict,
    ):
        self.id = task_id
        self.data = data
        self.status = "pending"
        self.assigned_worker: Optional[str] = None
        self.result: Optional[dict] = None
        self.subtasks: List[dict] = []
        self.completed_chunks: Dict[str, dict] = {}
        self.start_time = time.time()


class TaskManager:
    def __init__(self):
        self.workers: Dict[str, Worker] = {}
        self.tasks: Dict[str, Task] = {}
        self.tempo_chunk = 0
        self.tempo_full = 0

    async def register_worker(self, url: str):
        worker_id = str(uuid.uuid4())
        self.workers[worker_id] = Worker(worker_id, url)
        print(f"✅ Worker registrado: {url}")
        return worker_id

    async def create_task(self, data: dict):
        task_id = str(uuid.uuid4())
        task = Task(task_id, data)
        self.tasks[task_id] = task

        print(f"📝 Nova tarefa criada: {task_id}")

        num_workers = len([w for w in self.workers.values() if w.status]) - 1
        if num_workers == 0:
            print("⚠️ Nenhum worker disponível!")
            return task_id

        chunks = self.divide_task_into_chunks(data["start"], data["end"], num_workers)
        chunks.append({"chunk_id": "full", "start": data["start"], "end": data["end"]})
        task.subtasks = chunks

        await self.assign_task(task_id)
        return task_id

    async def assign_task(self, task_id: str):
        task = self.tasks[task_id]
        available = [w for w in self.workers.values() if w.status]

        if not available:
            print("⚠️ Nenhum worker disponível no momento.")
            return

        for i, chunk in enumerate(task.subtasks):
            if i < len(available):
                worker = available[i]
                worker.status = False

                print(
                    f"🚀 Range: {chunk['start']} - {chunk['end']} atribuído ao worker {worker.id}"
                )

                await self.send_chunk_to_worker(worker, task_id, chunk)

        task.status = "assigned"

    def divide_task_into_chunks(self, start: int, end: int, num_chunks: int):
        if num_chunks <= 0:
            num_chunks = 1

        range_size = end - start + 1
        chunk_size = range_size // num_chunks

        chunks = []
        for i in range(num_chunks):
            chunk_start = start + (i * chunk_size)
            chunk_end = end if i == num_chunks - 1 else chunk_start + chunk_size - 1

            chunks.append(
                {"chunk_id": f"chunk-{i}", "start": chunk_start, "end": chunk_end}
            )

        return chunks

    async def send_chunk_to_worker(self, worker: Worker, task_id: str, chunk: dict):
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
                        print(
                            f"✅ Worker {worker.id} recebeu o chunk: {result['chunk_id']} \n Tempo Utilizado: {result['tempo_calculo']}"
                        )
                    else:
                        print(
                            f"❌ Erro ao enviar para {worker.url}: Status {response.status}"
                        )
        except Exception as e:
            print(f"❌ Erro ao conectar com worker {worker.id}: {e}")
            worker.status = True

    async def process_result(self, task_id: str, result: dict):
        task = self.tasks[task_id]
        if not task:
            return {"error": "Tarefa não encontrada"}

        chunk_id = result.get("chunk_id")

        if chunk_id == "full":
            self.tempo_full = result.get("tempo_calculo", 0)
        else:
            self.tempo_chunk += result.get("tempo_calculo", 0)

        task.completed_chunks[chunk_id] = result
        tempo = result.get("tempo_calculo", "N/A")
        print(f"✅ Chunk {chunk_id} concluído em {tempo}s")

        if len(task.completed_chunks) == len(task.subtasks):
            elapsed = time.time() - task.start_time
            print(f"🎉 Tarefa {task_id[:8]} concluída em {elapsed:.2f}s")

            task.status = "completed"

            for worker in self.workers.values():
                worker.status = True

            self.print_comparison_result()

            return {
                "status": "ok",
                "message": "Tarefa concluída",
                "elapsed_time": elapsed,
            }
        else:
            return {"status": "ok", "message": "Chunk registrado"}

    def print_comparison_result(self):
        if self.tempo_full == 0:
            print("⚠️ Tempo full não calculado ainda")
            return

        diferenca = self.tempo_full - self.tempo_chunk
        percentual = (
            (abs(diferenca) / self.tempo_full * 100) if self.tempo_full > 0 else 0
        )

        print("\n" + "=" * 70)
        print("📊 ANÁLISE COMPARATIVA DE PERFORMANCE")
        print("=" * 70)

        print(f"\n📦 TAREFA INTEIRA (full):")
        print(f"   {self.tempo_full:.2f}s")

        print(f"\n🔀 CHUNKS DISTRIBUÍDOS (Soma dos tempos):")
        print(f"   {self.tempo_chunk:.2f}s")

        print(f"\n📈 COMPARAÇÃO:")
        print(f"   Diferença: {diferenca:.2f}s")

        if diferenca > 0:
            print(f"   ✨ {percentual:.2f}% mais rápido com chunks distribuídos")
        else:
            print(f"   ⚠️ {percentual:.2f}% mais lento com chunks distribuídos")

        print("\n" + "=" * 70 + "\n")
