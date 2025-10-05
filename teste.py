import requests
import time
import json
from typing import List, Dict


class GridComputingClient:
    def __init__(self, supervisor_url="http://localhost:8000"):
        self.supervisor_url = supervisor_url
        self.tasks = []

    def create_task(self, task_type: str, data: dict, priority: int = 5) -> str:
        """Cria uma nova tarefa no sistema"""
        response = requests.post(
            f"{self.supervisor_url}/task",
            json={"type": task_type, "data": data, "priority": priority},
        )

        if response.status_code == 200:
            task_id = response.json()["task_id"]
            self.tasks.append(task_id)
            print(f"✅ Tarefa criada: {task_id}")
            return task_id
        else:
            print(f"❌ Erro ao criar tarefa: {response.text}")
            return None

    def get_task_status(self, task_id: str) -> dict:
        """Obtém o status de uma tarefa"""
        response = requests.get(f"{self.supervisor_url}/task/{task_id}")
        if response.status_code == 200:
            return response.json()
        return None

    def wait_for_task(self, task_id: str, timeout: int = 60) -> dict:
        """Aguarda uma tarefa ser concluída"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            status = self.get_task_status(task_id)
            if status and status["status"] == "completed":
                return status
            elif status and status["status"] == "failed":
                print(f"❌ Tarefa {task_id} falhou!")
                return status

            time.sleep(1)

        print(f"⏱️ Timeout esperando tarefa {task_id}")
        return None

    def get_all_tasks(self) -> dict:
        """Obtém status de todas as tarefas"""
        response = requests.get(f"{self.supervisor_url}/tasks")
        if response.status_code == 200:
            return response.json()
        return None

    def get_workers_status(self) -> dict:
        """Obtém status de todos os workers"""
        response = requests.get(f"{self.supervisor_url}/workers")
        if response.status_code == 200:
            return response.json()
        return None


def test_prime_calculations():
    """Testa diferentes tipos de cálculos de primos"""
    client = GridComputingClient()

    print("\n" + "=" * 50)
    print("🧮 TESTE DE COMPUTAÇÃO EM GRADE - NÚMEROS PRIMOS")
    print("=" * 50 + "\n")

    # Verifica status dos workers
    print("📊 Status dos Workers:")
    workers = client.get_workers_status()
    if workers:
        print(f"   Total: {workers['total']}")
        print(f"   Disponíveis: {workers['available']}")
        print(f"   Ocupados: {workers['busy']}")
        print(f"   Offline: {workers['offline']}")
    print()

    # Teste 1: Encontrar primos em intervalos
    print("📝 Teste 1: Encontrar primos em diferentes intervalos")
    intervals = [
        (1, 1000),
        (1000, 2000),
        (2000, 3000),
        (3000, 4000),
        (4000, 5000),
        (5000, 6000),
        (6000, 7000),
        (7000, 8000),
        (8000, 9000),
        (9000, 10000),
    ]

    interval_tasks = []
    for start, end in intervals:
        task_id = client.create_task(
            "prime_range", {"start": start, "end": end}, priority=5
        )
        if task_id:
            interval_tasks.append(task_id)
            print(f"   📌 Intervalo [{start}, {end}] - Task ID: {task_id}")

    print("\n⏳ Aguardando conclusão das tarefas de intervalo...")

    # Aguarda todas as tarefas
    results = []
    for task_id in interval_tasks:
        result = client.wait_for_task(task_id, timeout=30)
        if result and result["status"] == "completed":
            res_data = result["result"]
            print(
                f"   ✅ Task {task_id}: Encontrados {res_data['count']} primos em {res_data['processing_time']}"
            )
            results.append(result)

    # Teste 2: Verificar se números grandes são primos
    print("\n📝 Teste 2: Verificar primalidade de números grandes")
    large_numbers = [
        1000000007,  # Primo grande conhecido
        1000000009,  # Primo grande conhecido
        1000000000,  # Não primo
        999999937,  # Primo
        2147483647,  # Primo de Mersenne (2^31 - 1)
    ]

    prime_check_tasks = []
    for number in large_numbers:
        task_id = client.create_task("prime_check", {"number": number}, priority=8)
        if task_id:
            prime_check_tasks.append((task_id, number))
            print(f"   📌 Verificando {number} - Task ID: {task_id}")

    print("\n⏳ Aguardando verificação de primalidade...")

    for task_id, number in prime_check_tasks:
        result = client.wait_for_task(task_id, timeout=30)
        if result and result["status"] == "completed":
            is_prime = result["result"]["is_prime"]
            status = "É PRIMO ✓" if is_prime else "NÃO é primo ✗"
            print(f"   {number}: {status}")

    # Teste 3: Fatoração de números
    print("\n📝 Teste 3: Fatoração em números primos")
    numbers_to_factor = [100, 1001, 12345, 999999, 1234567]

    factorization_tasks = []
    for number in numbers_to_factor:
        task_id = client.create_task(
            "prime_factorization", {"number": number}, priority=6
        )
        if task_id:
            factorization_tasks.append((task_id, number))
            print(f"   📌 Fatorando {number} - Task ID: {task_id}")

    print("\n⏳ Aguardando fatoração...")

    for task_id, number in factorization_tasks:
        result = client.wait_for_task(task_id, timeout=30)
        if result and result["status"] == "completed":
            factors = result["result"]["factors"]
            print(f"   {number} = {' × '.join(map(str, factors))}")

    # Teste 4: Encontrar o n-ésimo primo
    print("\n📝 Teste 4: Encontrar n-ésimos primos")
    nth_values = [10, 100, 500, 1000, 5000]

    nth_prime_tasks = []
    for n in nth_values:
        task_id = client.create_task("nth_prime", {"n": n}, priority=7)
        if task_id:
            nth_prime_tasks.append((task_id, n))
            print(f"   📌 Buscando {n}º primo - Task ID: {task_id}")

    print("\n⏳ Aguardando busca dos n-ésimos primos...")

    for task_id, n in nth_prime_tasks:
        result = client.wait_for_task(task_id, timeout=30)
        if result and result["status"] == "completed":
            prime = result["result"]["prime"]
            print(f"   O {n}º número primo é: {prime}")

    # Status final
    print("\n" + "=" * 50)
    print("📊 RESUMO FINAL")
    print("=" * 50)

    final_status = client.get_all_tasks()
    if final_status:
        print(f"Total de tarefas: {final_status['total']}")
        print(f"  - Pendentes: {final_status['pending']}")
        print(f"  - Em progresso: {final_status['in_progress']}")
        print(f"  - Completadas: {final_status['completed']}")
        print(f"  - Falhadas: {final_status['failed']}")

    workers = client.get_workers_status()
    if workers:
        print(f"\nStatus dos Workers:")
        for worker in workers["workers"]:
            print(f"  Worker {worker['id'][:8]}...")
            print(f"    - Status: {worker['status']}")
            print(f"    - Tarefas completadas: {worker['completed_tasks']}")
            print(f"    - Tarefas falhadas: {worker['failed_tasks']}")


def stress_test():
    """Teste de stress do sistema"""
    client = GridComputingClient()

    print("\n" + "=" * 50)
    print("🔥 TESTE DE STRESS")
    print("=" * 50 + "\n")

    # Cria muitas tarefas rapidamente
    num_tasks = 50
    print(f"Criando {num_tasks} tarefas simultâneas...")

    tasks = []
    for i in range(num_tasks):
        start = i * 100
        end = (i + 1) * 100
        task_id = client.create_task(
            "prime_range", {"start": start, "end": end}, priority=5
        )
        if task_id:
            tasks.append(task_id)

    print(f"✅ {len(tasks)} tarefas criadas!")
    print("⏳ Aguardando conclusão...")

    completed = 0
    failed = 0
    timeout_count = 0

    for task_id in tasks:
        result = client.wait_for_task(task_id, timeout=60)
        if result:
            if result["status"] == "completed":
                completed += 1
            elif result["status"] == "failed":
                failed += 1
        else:
            timeout_count += 1

    print(f"\n📊 Resultados do Teste de Stress:")
    print(f"  - Completadas: {completed}/{num_tasks}")
    print(f"  - Falhadas: {failed}/{num_tasks}")
    print(f"  - Timeout: {timeout_count}/{num_tasks}")


if __name__ == "__main__":
    # Aguarda sistema inicializar
    print("⏳ Aguardando sistema inicializar...")
    time.sleep(5)

    try:
        # Executa testes básicos
        test_prime_calculations()

        # Pergunta se quer executar teste de stress
        print("\n")
        response = input("Deseja executar o teste de stress? (s/n): ")
        if response.lower() == "s":
            stress_test()

    except Exception as e:
        print(f"❌ Erro durante os testes: {e}")
        print("Verifique se o sistema está rodando corretamente.")
