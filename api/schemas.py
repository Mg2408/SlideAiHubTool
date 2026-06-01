from pydantic import BaseModel


class ExtractionRequest(BaseModel):
    analyzer_id: str
    #document_url: str

    blob_url: str