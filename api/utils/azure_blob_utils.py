import os
from io import BytesIO
from datetime import datetime, timedelta
from config.settings import settings

from azure.storage.blob import (
    BlobServiceClient,
    ContainerClient,
    generate_blob_sas,
    BlobSasPermissions,
)
from azure.core.exceptions import ResourceNotFoundError

import logging

logging.getLogger("azure.core.pipeline.policies.http_logging_policy").setLevel(logging.ERROR)

# --------------------------------------------------
# Initialize Azure Blob clients
# --------------------------------------------------
blob_service = BlobServiceClient.from_connection_string(
    settings.AZURE_STORAGE_CONNECTION_STRING
)
container_client = blob_service.get_container_client(
    settings.AZURE_STORAGE_CONTAINER_NAME
)


# --------------------------------------------------
# Upload file to blob storage
# --------------------------------------------------
def upload_file_to_blob(file_obj, blob_path: str):
    try:
        blob_client = container_client.get_blob_client(blob_path)

        # Upload (handle both bytes and file-like objects)
        if hasattr(file_obj, "read"):
            blob_client.upload_blob(file_obj, overwrite=True)
        else:
            blob_client.upload_blob(BytesIO(file_obj), overwrite=True)

        blob_url = blob_client.url

        print(f"✅ Uploaded to {blob_url}")

        return blob_url

    except Exception as e:
        print(f"❌ Upload failed: {e}")
        return None


def delete_file_from_blob(blob_path):
    try:
        blob_client = container_client.get_blob_client(blob_path)
        blob_client.delete_blob()
    except Exception as e:
        print(f"❌ Deletion failed: {e}")


# --------------------------------------------------
# Download single file into memory
# --------------------------------------------------
def download_file_from_blob(blob_path: str):
    try:
        blob_client = container_client.get_blob_client(blob_path)
        if not blob_client.exists():
            return None
        buffer = BytesIO()
        buffer.write(blob_client.download_blob().readall())
        buffer.seek(0)
        return buffer

    except ResourceNotFoundError:
        return None
    except Exception as e:
        print(f"❌ Download failed: {e}")
        return None


# --------------------------------------------------
# Download entire "folder" (prefix)
# --------------------------------------------------
def download_blob_folder(prefix: str, local_output_dir: str):
    """
    Download all blobs under a prefix to local directory.
    Windows-safe, paginated, production-ready.
    """

    if not prefix.endswith("/"):
        prefix += "/"

    print(f"\nDownloading from container: {settings.AZURE_STORAGE_CONTAINER_NAME}")
    print(f"Prefix: {prefix}")
    print(f"Local output directory: {os.path.abspath(local_output_dir)}\n")

    try:
        blobs = container_client.list_blobs(name_starts_with=prefix)

        for blob in blobs:
            blob_name = blob.name

            # Skip folder placeholders
            if blob_name.endswith("/"):
                continue

            # Preserve folder structure
            relative_path = blob_name[len(prefix):]
            local_path = os.path.normpath(
                os.path.join(local_output_dir, relative_path)
            )

            os.makedirs(os.path.dirname(local_path), exist_ok=True)

            with open(local_path, "wb") as f:
                data = container_client.get_blob_client(blob_name).download_blob()
                f.write(data.readall())

            print(f"Downloaded: {blob_name}")
            print(f"   → {local_path}\n")

        print("✅ Download completed successfully.")

    except Exception as e:
        print(f"❌ Download failed: {e}")
        return None


# --------------------------------------------------
# Download PDF + generate inline SAS URL
# --------------------------------------------------
def download_document_file_from_blob(submission_id: str, template: str, expires_in: int = 3600):
    try:
        prefix = f"{template}/{submission_id}/"
        blobs = container_client.list_blobs(name_starts_with=prefix)

        # Support PDF, TIFF, and TIF extensions
        document_blobs = [
            blob.name for blob in blobs if blob.name.lower().endswith((".pdf", ".tif", ".tiff"))
        ]

        if not document_blobs:
            raise FileNotFoundError(
                f"No document file found for prefix: {prefix}"
            )

        document_blob_name = document_blobs[0]
        blob_client = container_client.get_blob_client(document_blob_name)

        # Determine content type based on extension
        file_extension = document_blob_name.lower().split('.')[-1]
        if file_extension == "pdf":
            content_type = "application/pdf"
        elif file_extension in ["tif", "tiff"]:
            content_type = "image/tiff"
        else:
            content_type = "application/octet-stream"  # fallback

        sas_token = generate_blob_sas(
            account_name=blob_service.account_name,
            container_name=settings.AZURE_STORAGE_CONTAINER_NAME,
            blob_name=document_blob_name,
            account_key=blob_service.credential.account_key,
            permission=BlobSasPermissions(read=True),
            expiry=datetime.utcnow() + timedelta(seconds=expires_in),
            content_disposition="inline",
            content_type=content_type,
        )

        public_url = f"{blob_client.url}?{sas_token}"

        return {
            "blob_url": blob_client.url,
            "public_url": public_url,
        }

    except FileNotFoundError as e:
        print(f"❌ {e}")
        return None

    except Exception as e:
        print(f"❌ Failed to generate document URL: {e}")
        return None


# --------------------------------------------------
# List top-level folders (submission_ids)
# --------------------------------------------------
def list_folders(prefix):
    folders = {}

    try:
        blobs = container_client.list_blobs(name_starts_with=prefix)

        for blob in blobs:
            parts = blob.name.split("/")
            if len(parts) < 2:
                continue

            submission_id = parts[1]
            last_modified = blob.last_modified.isoformat()

            if submission_id not in folders:
                folders[submission_id] = last_modified
            else:
                folders[submission_id] = max(
                    folders[submission_id], last_modified
                )

        return [
            {
                "submission_id": k,
                "last_modified": v,
            }
            for k, v in folders.items()
        ]

    except Exception as e:
        print(f"❌ Failed to list folders: {e}")
        return []


# --------------------------------------------------
# Main runner
# --------------------------------------------------
if __name__ == "__main__":
    import uuid
    print("Starting the process")
    template = "mortgage"
    # template = "wind_mit"
    # # Download all folders
    # folders = list_folders(prefix=template)
    # print(f"Found {len(folders)} folders:")
    # for folder in folders:
    #     print(f" - {folder['submission_id']} (last modified: {folder['last_modified']})")
    #     submission_id = folder["submission_id"]
    #     LOCAL_OUTPUT_DIR = f"../output/{template}/{submission_id}"
    #     os.makedirs(os.path.dirname(LOCAL_OUTPUT_DIR), exist_ok=True)
    #     download_blob_folder(prefix=submission_id, local_output_dir=LOCAL_OUTPUT_DIR)
    # print("Downloading all folders completed.")
    #
    # download entire folder for a given submission_id

    # submission_id = "49af5ddbfd604de6aee52c524586bc93"
    # LOCAL_OUTPUT_DIR = f"../output/{template}/{submission_id}"
    # os.makedirs(os.path.dirname(LOCAL_OUTPUT_DIR), exist_ok=True)
    # download_blob_folder(
    #     prefix=f"{template}/{submission_id}",
    #     local_output_dir=LOCAL_OUTPUT_DIR,
    # )
    #
    # # download PDF file for a particular submission id
    # submission_id = "29c68fb88b43411aae4e4008c2ee75d2"
    # obj = download_pdf_file_from_blob(submission_id=submission_id,template="wind_mit")
    # url = obj["public_url"]
    # print(f"Generated PDF URL: {url}")
    #
    # # upload a file to blob storage
    # submission_id = uuid.uuid4().hex
    # file_path = "../../docs/Wind_mit/WinMit_2.pdf"
    #
    # with open(file_path, "rb") as f:
    #     file_content = f.read()
    # filename = os.path.basename(file_path)
    # print(filename)
    # blob_path = f"wind_mit/{submission_id}/{filename}"
    # upload_file_to_blob(file_obj=file_content, blob_path=blob_path)
    #
    # # download file for a submission id
    # submission_id = "29c68fb88b43411aae4e4008c2ee75d2"
    # filename = "WinMit_2.pdf"
    # LOCAL_OUTPUT_DIR = f"../output/wind_mit/{submission_id}"
    # blob_path = f"wind_mit/{submission_id}/{filename}"
    # file_buffer = download_file_from_blob(blob_path)
    # local_path = f"{LOCAL_OUTPUT_DIR}/{filename}"
    # with open(local_path, "wb") as f:
    #     f.write(file_buffer.read())
