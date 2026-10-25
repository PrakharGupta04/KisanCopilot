"""
Observability and Telemetry: Langfuse tracing wrapper and CrewAI step/task callbacks.
Gracefully operates in local mode when Langfuse credentials are not provided.
"""
from datetime import datetime
import json
import logging
import os
from typing import Any, Dict, List, Optional

logger = logging.getLogger("kisan_copilot.observability")
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")

_langfuse_client = None
try:
    pk = os.getenv("LANGFUSE_PUBLIC_KEY")
    sk = os.getenv("LANGFUSE_SECRET_KEY")
    host = os.getenv("LANGFUSE_HOST", "https://cloud.langfuse.com")
    if pk and sk and not pk.startswith("pk-lf-placeholder"):
        from langfuse import Langfuse
        _langfuse_client = Langfuse(public_key=pk, secret_key=sk, host=host)
        logger.info("Langfuse cloud telemetry initialized successfully.")
    else:
        logger.info("Langfuse credentials not set. Telemetry running in structured local logger mode.")
except Exception as e:
    logger.warning(f"Could not initialize Langfuse: {e}. Falling back to local logging.")


class WorkflowTelemetry:
    """Records spans, execution durations, and step outputs for a workflow run."""

    def __init__(self, run_id: str, farmer_id: str):
        self.run_id = run_id
        self.farmer_id = farmer_id
        self.start_time = datetime.utcnow()
        self.spans: List[Dict[str, Any]] = []
        self.errors: List[str] = []
        self.langfuse_trace = None

        if _langfuse_client:
            try:
                self.langfuse_trace = _langfuse_client.trace(
                    id=self.run_id,
                    name="kisan_copilot_recommendation",
                    metadata={"farmer_id": self.farmer_id},
                    start_time=self.start_time,
                )
            except Exception as e:
                logger.warning(f"Failed to create Langfuse trace: {e}")

    def start_span(self, name: str, input_data: Any) -> Dict[str, Any]:
        span_data = {
            "name": name,
            "start_time": datetime.utcnow().isoformat(),
            "input": str(input_data)[:500],
            "status": "RUNNING",
        }
        self.spans.append(span_data)
        logger.info(f"[{self.run_id[:8]}] START SPAN: {name}")

        if self.langfuse_trace:
            try:
                span_data["_lf_span"] = self.langfuse_trace.span(
                    name=name,
                    input=input_data,
                    start_time=datetime.utcnow()
                )
            except Exception:
                pass

        return span_data

    def end_span(self, span_data: Dict[str, Any], output_data: Any, error: Optional[str] = None):
        span_data["end_time"] = datetime.utcnow().isoformat()
        span_data["output"] = str(output_data)[:500] if output_data else None
        span_data["status"] = "ERROR" if error else "SUCCESS"
        if error:
            span_data["error"] = error
            self.errors.append(f"{span_data['name']}: {error}")
            logger.error(f"[{self.run_id[:8]}] ERROR SPAN {span_data['name']}: {error}")
        else:
            logger.info(f"[{self.run_id[:8]}] COMPLETED SPAN: {span_data['name']}")

        lf_span = span_data.get("_lf_span")
        if lf_span:
            try:
                lf_span.end(
                    output=output_data,
                    status_message=error,
                    level="ERROR" if error else "DEFAULT"
                )
            except Exception:
                pass

    def finish(self, status: str = "COMPLETED", output_summary: Any = None):
        duration = (datetime.utcnow() - self.start_time).total_seconds()
        logger.info(f"[{self.run_id[:8]}] FINISHED RUN in {duration:.2f}s with status {status}")

        if self.langfuse_trace:
            try:
                self.langfuse_trace.update(
                    output=output_summary,
                    metadata={"duration_sec": duration, "status": status}
                )
            except Exception:
                pass


def crew_step_callback(step_output):
    """Callback triggered by CrewAI after every agent tool call or thought step."""
    logger.debug(f"[CrewAI Step] {str(step_output)[:200]}")


def crew_task_callback(task_output):
    """Callback triggered by CrewAI after a task is completed."""
    logger.info(f"[CrewAI Task Complete] Agent: {getattr(task_output, 'agent', 'Unknown')} | Result snippet: {str(task_output)[:150]}")
