import json
import os
import asyncio
from datetime import datetime
from typing import Optional, Dict, Any
import aiofiles
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

CHECKPOINT_DIR = "/app/checkpoints"


async def ensure_checkpoint_dir():
    """Garante que o diretório de checkpoints existe"""
    os.makedirs(CHECKPOINT_DIR, exist_ok=True)


async def save_checkpoint(task_id: str, data: Dict[str, Any]) -> bool:
    """Salva o estado de uma tarefa em um checkpoint"""
    await ensure_checkpoint_dir()

    checkpoint_file = os.path.join(CHECKPOINT_DIR, f"{task_id}.json")

    try:
        checkpoint_data = {
            "task_id": task_id,
            "timestamp": datetime.now().isoformat(),
            "data": data,
        }

        # Salva de forma assíncrona
        async with aiofiles.open(checkpoint_file, mode="w") as f:
            await f.write(json.dumps(checkpoint_data, indent=2))

        logger.info(f"Checkpoint saved for task {task_id}")
        return True

    except Exception as e:
        logger.error(f"Failed to save checkpoint for task {task_id}: {e}")
        return False


async def load_checkpoint(task_id: str) -> Optional[Dict[str, Any]]:
    """Carrega o checkpoint de uma tarefa"""
    checkpoint_file = os.path.join(CHECKPOINT_DIR, f"{task_id}.json")

    if not os.path.exists(checkpoint_file):
        logger.warning(f"No checkpoint found for task {task_id}")
        return None

    try:
        async with aiofiles.open(checkpoint_file, mode="r") as f:
            content = await f.read()
            checkpoint_data = json.loads(content)
            logger.info(f"Checkpoint loaded for task {task_id}")
            return checkpoint_data["data"]

    except Exception as e:
        logger.error(f"Failed to load checkpoint for task {task_id}: {e}")
        return None


async def rollback_task(task_id: str) -> bool:
    """Faz rollback de uma tarefa para o último checkpoint"""
    checkpoint_data = await load_checkpoint(task_id)

    if checkpoint_data:
        logger.info(f"Rolling back task {task_id} to checkpoint")
        # O manager irá usar esses dados para restaurar o estado da tarefa
        return True

    return False


async def delete_checkpoint(task_id: str) -> bool:
    """Remove o checkpoint de uma tarefa (após conclusão bem-sucedida)"""
    checkpoint_file = os.path.join(CHECKPOINT_DIR, f"{task_id}.json")

    try:
        if os.path.exists(checkpoint_file):
            os.remove(checkpoint_file)
            logger.info(f"Checkpoint deleted for task {task_id}")
            return True
    except Exception as e:
        logger.error(f"Failed to delete checkpoint for task {task_id}: {e}")

    return False


async def list_checkpoints() -> list:
    """Lista todos os checkpoints disponíveis"""
    await ensure_checkpoint_dir()

    checkpoints = []
    for filename in os.listdir(CHECKPOINT_DIR):
        if filename.endswith(".json"):
            task_id = filename.replace(".json", "")
            checkpoint_data = await load_checkpoint(task_id)
            if checkpoint_data:
                checkpoints.append(
                    {
                        "task_id": task_id,
                        "status": checkpoint_data.get("status"),
                        "created_at": checkpoint_data.get("created_at"),
                    }
                )

    return checkpoints


async def cleanup_old_checkpoints(days: int = 7) -> int:
    """Remove checkpoints mais antigos que o número especificado de dias"""
    await ensure_checkpoint_dir()

    removed_count = 0
    cutoff_date = datetime.now().timestamp() - (days * 24 * 60 * 60)

    for filename in os.listdir(CHECKPOINT_DIR):
        if filename.endswith(".json"):
            filepath = os.path.join(CHECKPOINT_DIR, filename)

            try:
                file_age = os.path.getmtime(filepath)
                if file_age < cutoff_date:
                    os.remove(filepath)
                    removed_count += 1
                    logger.info(f"Removed old checkpoint: {filename}")
            except Exception as e:
                logger.error(f"Failed to remove old checkpoint {filename}: {e}")

    return removed_count
