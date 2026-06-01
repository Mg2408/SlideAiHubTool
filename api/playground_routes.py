from fastapi import APIRouter
from pydantic import BaseModel

import logging


router = APIRouter()

logger = logging.getLogger(__name__)


# =========================================================
# REQUEST MODEL
# =========================================================

class PlaygroundSessionRequest(BaseModel):

    analyzer_id: str
    blob_url: str


# =========================================================
# PLAYGROUND URL
# =========================================================

PLAYGROUND_URL = (
    "https://ai.azure.com/nextgen/r/"
    "biHtpIoDSUGwJL7jWoedCg,"
    "AIAgents001,,aiaifoundry001,"
    "proj-001/build/agents/"
    "cu-openapi-agent-v3/build"
)


# =========================================================
# PREPARE PLAYGROUND SESSION
# =========================================================

@router.post("/prepare-playground-session")
async def prepare_playground_session(
    request: PlaygroundSessionRequest
):

    logger.info(
        f"Preparing playground session | "
        f"analyzer={request.analyzer_id}"
    )

    payload = {

        "analyzer_id":
            request.analyzer_id,

        "blob_url":
            request.blob_url
    }

    return {

        "message":
            "Payload prepared successfully",

        "playground_url":
            PLAYGROUND_URL,

        "payload":
            payload
    }