import logging

from azure.ai.contentunderstanding import (
    ContentUnderstandingClient
)

from azure.ai.contentunderstanding.models import (
    AnalysisInput,
    AnalysisResult
)

from azure.core.credentials import (
    AzureKeyCredential
)

from azure.core.exceptions import AzureError

from azure.identity import DefaultAzureCredential

from config.settings import settings


logger = logging.getLogger(__name__)


# =========================================================
# HELPER
# =========================================================

def _find_usage_object(payload):

    if isinstance(payload, dict):

        usage = payload.get("usage")

        if isinstance(usage, dict):
            return usage

        for value in payload.values():

            nested = _find_usage_object(value)

            if isinstance(nested, dict):
                return nested

    elif isinstance(payload, list):

        for item in payload:

            nested = _find_usage_object(item)

            if isinstance(nested, dict):
                return nested

    return None


# =========================================================
# MAIN EXTRACTION METHOD
# =========================================================

def analyze_document_with_azure_content_understanding(
    filename: str,
    file_url: str,
) -> dict:

    """
    Analyze a document using Azure Content Understanding.

    Args:
        filename: Original filename
        file_url: SAS URL of the document

    Returns:
        Raw result dict from Azure Content Understanding
    """

    try:

        analyzer_id = settings.MORTGAGE_ANALYZER_ID

        logger.info(
            f"Using SAS URL for: {filename}"
        )

        # =========================================
        # AUTH
        # =========================================

        credential = (

            AzureKeyCredential(
                settings.AZURE_SUBSCRIPTION_KEY
            )

            if "{{CONTENT_UNDERSTANDING_KEY}}"
               not in settings.AZURE_SUBSCRIPTION_KEY

            else DefaultAzureCredential()
        )

        # =========================================
        # CLIENT
        # =========================================

        client = ContentUnderstandingClient(
            endpoint=settings.AZURE_ENDPOINT,
            credential=credential,
            api_version=settings.AZURE_API_VERSION,
        )

        # =========================================
        # ANALYZE
        # =========================================

        logger.info(
            f"Analyzing '{filename}' "
            f"with analyzer '{analyzer_id}'..."
        )

        poller = client.begin_analyze(
            analyzer_id=analyzer_id,
            inputs=[
                AnalysisInput(
                    url=file_url
                )
            ],
        )

        result: AnalysisResult = poller.result()

        logger.info(
            "Content Understanding analysis complete."
        )

        result_dict = result.as_dict()

        # =========================================
        # USAGE EXTRACTION
        # =========================================

        if "usage" not in result_dict:

            try:

                polling_response = getattr(
                    getattr(
                        poller,
                        "_polling_method",
                        None
                    ),
                    "_pipeline_response",
                    None
                )

                http_response = getattr(
                    polling_response,
                    "http_response",
                    None
                )

                raw_payload = (
                    http_response.json()
                    if http_response
                    else None
                )

                raw_usage = _find_usage_object(
                    raw_payload
                )

                if isinstance(raw_usage, dict):

                    result_dict["usage"] = raw_usage

            except Exception:

                # best effort only
                pass

        # =========================================
        # LOG USAGE METRICS
        # =========================================

        usage = result_dict.get("usage", {})

        tokens = usage.get("tokens", {})

        logger.info(
            f"CU usage metrics | "
            f"pages={usage.get('documentPagesStandard')} | "
            f"contextualization_tokens={usage.get('contextualizationTokens')} | "
            f"cu_input_tokens={tokens.get('gpt-4.1-mini-input')} | "
            f"cu_output_tokens={tokens.get('gpt-4.1-mini-output')}"
        )

        return result_dict

    except AzureError as e:

        logger.error(
            f"Azure error: {e.message}"
        )

        raise

    except Exception as e:

        logger.error(
            f"Content Understanding error: {e}"
        )

        raise