"""Background worker process for the EduAgent task queue.

Initializes the full ApplicationServices container and runs a polling
loop that dequeues and processes jobs.  Uses structlog for structured
JSON logging in production.
"""

from __future__ import annotations

import time

import structlog

from app.api.container import build_runtime_application_services
from app.core.logging import configure_logging
from app.core.prometheus import WORKER_TASKS_TOTAL, WORKER_TASK_DURATION_SECONDS
from app.queue.broker import Worker

logger = structlog.get_logger()


def main() -> None:
    configure_logging(json_output=True, log_level="INFO")
    logger.info("worker.init", msg="Initializing worker application services")
    services = build_runtime_application_services()
    worker = Worker(broker=services.broker, context=services)

    logger.info("worker.start", msg="Starting worker loop")
    while True:
        try:
            processed = worker.run_batch(max_jobs=10)
            if processed > 0:
                logger.info("worker.batch_complete", processed=processed)
            else:
                time.sleep(1.0)
        except KeyboardInterrupt:
            logger.info("worker.shutdown", msg="Received interrupt, shutting down")
            break
        except Exception:
            logger.exception("worker.error", msg="Worker encountered unexpected error")
            time.sleep(5.0)


if __name__ == "__main__":
    main()
