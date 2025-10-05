import math
from typing import List, Dict, Any
import time
import logging

logger = logging.getLogger(__name__)


class PrimeCalculator:
    """Classe para cálculos relacionados a números primos"""

    def __init__(self):
        self.cache = {}  # Cache para números já verificados
        self.max_cached_prime = 2

    def is_prime(self, n: int) -> bool:
        """Verifica se um número é primo usando o método otimizado"""
        if n < 2:
            return False
        if n == 2:
            return True
        if n % 2 == 0:
            return False

        # Verifica cache
        if n in self.cache:
            return self.cache[n]

        # Verifica divisibilidade até a raiz quadrada
        sqrt_n = int(math.sqrt(n))
        for i in range(3, sqrt_n + 1, 2):
            if n % i == 0:
                self.cache[n] = False
                return False

        self.cache[n] = True
        return True

    def find_primes_in_range(self, start: int, end: int) -> Dict[str, Any]:
        """Encontra todos os números primos em um intervalo"""
        start_time = time.time()
        primes = []

        # Ajusta início para número ímpar se for par (exceto 2)
        if start <= 2:
            if 2 <= end:
                primes.append(2)
            start = 3
        elif start % 2 == 0:
            start += 1

        # Verifica apenas números ímpares
        for num in range(start, end + 1, 2):
            if self.is_prime(num):
                primes.append(num)

        elapsed_time = time.time() - start_time

        return {
            "start": start,
            "end": end,
            "count": len(primes),
            "primes": primes,
            "processing_time": f"{elapsed_time:.4f} seconds",
        }

    def prime_factorization(self, n: int) -> List[int]:
        """Fatora um número em seus fatores primos"""
        if n < 2:
            return []

        factors = []

        # Remove fatores de 2
        while n % 2 == 0:
            factors.append(2)
            n = n // 2

        # Verifica fatores ímpares
        i = 3
        while i * i <= n:
            while n % i == 0:
                factors.append(i)
                n = n // i
            i += 2

        # Se n ainda é maior que 2, então é primo
        if n > 2:
            factors.append(n)

        return factors

    def find_nth_prime(self, n: int) -> int:
        """Encontra o n-ésimo número primo"""
        if n == 1:
            return 2

        count = 1
        candidate = 3

        while count < n:
            if self.is_prime(candidate):
                count += 1
            if count < n:
                candidate += 2

        return candidate

    def sieve_of_eratosthenes(self, limit: int) -> List[int]:
        """Implementa o Crivo de Eratóstenes para encontrar primos até um limite"""
        if limit < 2:
            return []

        # Cria array booleano "is_prime" e inicializa todos como True
        is_prime = [True] * (limit + 1)
        is_prime[0] = is_prime[1] = False

        for i in range(2, int(math.sqrt(limit)) + 1):
            if is_prime[i]:
                # Marca múltiplos de i como não primos
                for j in range(i * i, limit + 1, i):
                    is_prime[j] = False

        # Coleta todos os números primos
        primes = [num for num, prime in enumerate(is_prime) if prime]
        return primes

    def is_mersenne_prime(self, p: int) -> bool:
        """Verifica se 2^p - 1 é um número primo (Primo de Mersenne)"""
        if not self.is_prime(p):
            return False

        mersenne = (2**p) - 1
        return self.is_prime(mersenne)

    def goldbach_conjecture(self, n: int) -> List[tuple]:
        """
        Encontra pares de primos que somam n (Conjectura de Goldbach)
        Todo número par maior que 2 pode ser expresso como soma de dois primos
        """
        if n % 2 != 0 or n < 4:
            return []

        pairs = []
        for i in range(2, n // 2 + 1):
            if self.is_prime(i) and self.is_prime(n - i):
                pairs.append((i, n - i))

        return pairs

    def twin_primes(self, limit: int) -> List[tuple]:
        """Encontra primos gêmeos até um limite (primos que diferem em 2)"""
        primes = self.sieve_of_eratosthenes(limit)
        twins = []

        for i in range(len(primes) - 1):
            if primes[i + 1] - primes[i] == 2:
                twins.append((primes[i], primes[i + 1]))

        return twins

    def is_prime_optimized(self, n: int) -> bool:
        """
        Versão otimizada para números muito grandes usando teste de Miller-Rabin
        (probabilístico mas muito eficiente)
        """
        if n < 2:
            return False
        if n == 2 or n == 3:
            return True
        if n % 2 == 0:
            return False

        # Escreve n-1 como 2^r * d
        r, d = 0, n - 1
        while d % 2 == 0:
            r += 1
            d //= 2

        # Testemunhas para teste determinístico até 2^64
        witnesses = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37]

        for a in witnesses:
            if a >= n:
                continue

            x = pow(a, d, n)
            if x == 1 or x == n - 1:
                continue

            for _ in range(r - 1):
                x = pow(x, 2, n)
                if x == n - 1:
                    break
            else:
                return False

        return True

    def prime_gap(self, n: int) -> int:
        """Encontra a diferença entre n e o próximo primo"""
        if self.is_prime(n):
            return 0

        next_num = n + 1
        while not self.is_prime(next_num):
            next_num += 1

        return next_num - n
