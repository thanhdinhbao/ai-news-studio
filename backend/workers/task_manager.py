import uuid
import traceback
from concurrent.futures import ThreadPoolExecutor, Future
from datetime import datetime
from typing import Callable, Dict, Any, Optional
from sqlalchemy.orm import Session
from backend.database import engine
from backend.models import Task
from backend.workers.signals import signals
from backend.utils.logger import get_logger

logger = get_logger("task_manager")

class TaskManager:
    def __init__(self, max_workers: int = 3):
        self.executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="StudioWorker")
        self.running_futures: Dict[str, Future] = {}
        self.active_tasks: Dict[str, Dict[str, Any]] = {}

    def submit_task(self, name: str, task_type: str, func: Callable, *args, **kwargs) -> str:
        task_id = str(uuid.uuid4())
        
        # Persist task in DB with dedicated un-scoped session
        with Session(engine) as db:
            db_task = Task(
                id=task_id,
                name=name,
                task_type=task_type,
                status="pending",
                progress=0,
                current_step="Queued",
                total_steps=1,
                message="Đang chờ trong hàng đợi..."
            )
            db.add(db_task)
            db.commit()

        self.active_tasks[task_id] = {
            "id": task_id,
            "name": name,
            "type": task_type,
            "status": "pending",
            "progress": 0,
            "step": "Queued",
            "message": "Đang chờ..."
        }

        signals.emit("task_created", self.active_tasks[task_id])

        # Submit to thread pool
        future = self.executor.submit(self._run_task, task_id, func, *args, **kwargs)
        self.running_futures[task_id] = future
        return task_id

    def update_progress(self, task_id: str, progress: int, step: str = "", message: str = ""):
        if task_id in self.active_tasks:
            self.active_tasks[task_id]["progress"] = progress
            if step:
                self.active_tasks[task_id]["step"] = step
            if message:
                self.active_tasks[task_id]["message"] = message

        with Session(engine) as db:
            try:
                db_task = db.query(Task).filter(Task.id == task_id).first()
                if db_task:
                    db_task.progress = progress
                    if step:
                        db_task.current_step = step
                    if message:
                        db_task.message = message
                    db.commit()
            except Exception as e:
                logger.error(f"Error updating task {task_id} in DB: {e}")

        signals.emit("task_progress", {
            "task_id": task_id,
            "progress": progress,
            "step": step,
            "message": message
        })

    def _run_task(self, task_id: str, func: Callable, *args, **kwargs):
        logger.info(f"Starting task [{task_id}]")
        self._set_task_status(task_id, "running", step="Đang thực hiện...", progress=5)
        try:
            # Inject task_id as first param or in kwargs if supported
            result = func(task_id=task_id, *args, **kwargs)
            self._set_task_status(task_id, "completed", step="Hoàn tất", progress=100, message="Thực thi thành công")
            logger.info(f"Task [{task_id}] completed successfully.")
            signals.emit("task_completed", {"task_id": task_id, "result": result})
            return result
        except Exception as e:
            err_trace = traceback.format_exc()
            logger.error(f"Task [{task_id}] failed: {e}\n{err_trace}")
            self._set_task_status(task_id, "failed", step="Thất bại", message=str(e), error_details=err_trace)
            signals.emit("task_failed", {"task_id": task_id, "error": str(e), "trace": err_trace})
        finally:
            if task_id in self.running_futures:
                del self.running_futures[task_id]

    def _set_task_status(self, task_id: str, status: str, step: str = "", progress: Optional[int] = None, message: str = "", error_details: Optional[str] = None):
        if task_id in self.active_tasks:
            self.active_tasks[task_id]["status"] = status
            if step:
                self.active_tasks[task_id]["step"] = step
            if progress is not None:
                self.active_tasks[task_id]["progress"] = progress
            if message:
                self.active_tasks[task_id]["message"] = message

        with Session(engine) as db:
            try:
                db_task = db.query(Task).filter(Task.id == task_id).first()
                if db_task:
                    db_task.status = status
                    if step:
                        db_task.current_step = step
                    if progress is not None:
                        db_task.progress = progress
                    if message:
                        db_task.message = message
                    if error_details:
                        db_task.error_details = error_details
                    db.commit()
            except Exception as e:
                logger.error(f"Error updating task status {task_id}: {e}")

    def get_task_status(self, task_id: str) -> Optional[Dict[str, Any]]:
        if task_id in self.active_tasks:
            return self.active_tasks[task_id]
        with Session(engine) as db:
            db_task = db.query(Task).filter(Task.id == task_id).first()
            if db_task:
                return {
                    "id": db_task.id,
                    "name": db_task.name,
                    "type": db_task.task_type,
                    "status": db_task.status,
                    "progress": db_task.progress,
                    "step": db_task.current_step,
                    "message": db_task.message,
                    "error_details": db_task.error_details,
                    "created_at": db_task.created_at.isoformat() if db_task.created_at else None
                }
            return None

task_manager = TaskManager(max_workers=3)
