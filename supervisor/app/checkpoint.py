import json
import os
from typing import Optional

CHECKPOINT_DIR = "checkpoints"

os.makedirs(CHECKPOINT_DIR, exist_ok=True)


def save_checkpoint(task_id: str, data: dict) -> bool:
    """Salva o estado de uma tarefa"""
    try:
        filepath = os.path.join(CHECKPOINT_DIR, f"checkpoints.json")
        with open(filepath, "w") as f:
            json.dump(data, f)
        return True
    except Exception:
        return False


def load_checkpoint(task_id: str) -> Optional[dict]:
    """Carrega o checkpoint de uma tarefa"""
    filepath = os.path.join(CHECKPOINT_DIR, f"{task_id}.json")
    if not os.path.exists(filepath):
        return None
    try:
        with open(filepath, "r") as f:
            return json.load(f)
    except Exception:
        return None


def rollback_task(task_id: str) -> Optional[dict]:
    """Retorna os dados do último checkpoint para restaurar a tarefa"""
    return load_checkpoint(task_id)


def delete_checkpoint(task_id: str) -> bool:
    """Remove o checkpoint de uma tarefa concluída"""
    filepath = os.path.join(CHECKPOINT_DIR, f"{task_id}.json")
    if os.path.exists(filepath):
        os.remove(filepath)
        return True
    return False


def list_checkpoints() -> list:
    """Lista todos os checkpoints disponíveis"""
    checkpoints = []
    for filename in os.listdir(CHECKPOINT_DIR):
        if filename.endswith(".json"):
            task_id = filename.replace(".json", "")
            checkpoints.append(task_id)
    return checkpoints
