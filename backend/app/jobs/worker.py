from __future__ import annotations

import logging
import socket
import time

from app.db import SessionLocal
from app.jobs.queue import register_handler, run_one_job

logger = logging.getLogger("safevoice.worker")


def register_all_handlers() -> None:
    from app.recording.pipeline import handle_process_recording
    from app.services.collection_service import handle_collect_url, handle_demo_load, handle_scan_video_comments
    from app.services.classification_service import handle_classify_content
    from app.services.report_service import handle_render_report_pdf
    from app.services.upload_service import handle_malware_scan

    register_handler("process_recording", handle_process_recording)
    register_handler("collect_url", handle_collect_url)
    register_handler("scan_video_comments", handle_scan_video_comments)
    register_handler("demo_load", handle_demo_load)
    register_handler("classify_content", handle_classify_content)
    register_handler("render_report_pdf", handle_render_report_pdf)
    register_handler("malware_scan", handle_malware_scan)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    register_all_handlers()
    worker_id = f"{socket.gethostname()}-worker"
    logger.info("SafeVoice worker started: %s", worker_id)
    while True:
        with SessionLocal() as db:
            processed = run_one_job(db, worker_id)
        if processed is None:
            time.sleep(1.0)


if __name__ == "__main__":
    main()
