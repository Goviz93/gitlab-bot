# webhook/job_queue.py

import json
import os
import fcntl

QUEUE_FILE = "/opt/gitlab-bot/job_queue.json"


class JobQueue:

    @staticmethod
    def enqueue(job: dict):
        """Agrega un job al archivo JSON de manera segura."""
        jobs = JobQueue._load_jobs()
        jobs.append(job)
        JobQueue._save_jobs(jobs)

    @staticmethod
    def dequeue():
        """Extrae el primer job de la cola. Retorna None si está vacío."""
        jobs = JobQueue._load_jobs()

        if not jobs:
            return None

        job = jobs.pop(0)
        JobQueue._save_jobs(jobs)
        return job

    @staticmethod
    def _load_jobs():
        """Lee la cola desde el archivo JSON usando lock."""
        if not os.path.exists(QUEUE_FILE):
            return []

        with open(QUEUE_FILE, "r") as f:
            # Lock compartido (lectura)
            fcntl.flock(f, fcntl.LOCK_SH)
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    @staticmethod
    def _save_jobs(jobs):
        """Guarda la cola en disco usando lock exclusivo."""
        with open(QUEUE_FILE, "w") as f:
            # Lock exclusivo (escritura)
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(jobs, f, indent=2)
            fcntl.flock(f, fcntl.LOCK_UN)
