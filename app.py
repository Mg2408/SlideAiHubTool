from fastapi import FastAPI, Request
import time
import logging
import uuid
import os


from api.schemas import ExtractionRequest
from api.cu_client import (
    analyze_document_with_azure_content_understanding
)
from api.playground_routes import (
    router as playground_router
)

app = FastAPI()

app.include_router(playground_router)
logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)


@app.get("/")
def health():
    return {"status": "running"}


@app.post("/extract")
async def extract(
    extraction_request: ExtractionRequest,
    request: Request
):

    overall_start = time.time()

    correlation_id = str(uuid.uuid4())

    # =========================================
    # TRACE CONTEXT
    # =========================================

    traceparent = request.headers.get("traceparent")
    x_request_id = request.headers.get("x-request-id")

    logger.info(
        f"Request received | "
        f"correlation_id={correlation_id} | "
        f"traceparent={traceparent} | "
        f"x_request_id={x_request_id}"
    )

    logger.info(
        f"Starting extraction | "
        f"analyzer={extraction_request.analyzer_id}"
    )

    filename = os.path.basename(
        extraction_request.blob_url.split("?")[0]
    )

    logger.info(
        f"Using blob URL directly | "
        f"filename={filename}"
    )

    # =========================================
    # CONTENT UNDERSTANDING
    # =========================================

    extraction_start = time.time()

    result = analyze_document_with_azure_content_understanding(
        filename=filename,
        file_url=extraction_request.blob_url
    )

    extraction_latency = round(
        time.time() - extraction_start,
        2
    )

    total_latency = round(
        time.time() - overall_start,
        2
    )

    logger.info(
        f"Extraction completed | "
        f"filename={filename} | "
        f"extraction_latency={extraction_latency}s | "
        f"total_latency={total_latency}s | "
        f"correlation_id={correlation_id}"
    )

    return {
        "observability_metrics": {
            "correlation_id": correlation_id,
            "filename": filename,
            "extraction_latency_sec": extraction_latency,
            "total_latency_sec": total_latency,
            "traceparent": traceparent
        },

        "content_understanding_response": result
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)