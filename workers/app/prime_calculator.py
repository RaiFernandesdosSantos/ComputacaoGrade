import math
import time
from typing import Dict, Any
import logging

logger = logging.getLogger(__name__)


class PrimeCalculator:
    def __init__(self):
        self.cache = {}
        self.max_cached_prime = 2

    def is_prime(self, n: int) -> bool:
        if n < 2:
            return False
        if n == 2:
            return True
        if n % 2 == 0:
            return False

        if n in self.cache:
            return self.cache[n]

        sqrt_n = int(math.sqrt(n))
        for i in range(3, sqrt_n + 1, 2):
            if n % i == 0:
                self.cache[n] = False
                return False

        self.cache[n] = True
        return True

    def find_primes_in_range(self, start: int, end: int) -> Dict[str, Any]:
        start_time = time.time()
        primes = []

        if start <= 2:
            if 2 <= end:
                primes.append(2)
            start = 3
        elif start % 2 == 0:
            start += 1

        for num in range(start, end + 1, 2):
            if self.is_prime(num):
                primes.append(num)

        elapsed_time = time.time() - start_time

        return {
            "start": start,
            "end": end,
            "quantidade": len(primes),
            "primos": primes,
            "processing_time": round(elapsed_time, 4),
        }
