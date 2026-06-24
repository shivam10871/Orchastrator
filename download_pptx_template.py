import os
import logging
import boto3
import shared_config


def download_pptx_template() -> bool:
    """
    Downloads PPTX template (environment specific) from S3.
    Does NOT require versioning. Always overwrites local file.
    """
    bucket_name = shared_config.CONFIG["GH_SCRIPT_BUCKET"]
    pptx_key = shared_config.CONFIG["PPTX_TEMPLATE"]
    pptx_dir = shared_config.CONFIG["PPTX_DIR"]

    try:
        os.makedirs(pptx_dir, exist_ok=True)
        local_path = os.path.join(pptx_dir, pptx_key)

        logging.info(f"Downloading PPTX template: s3://{bucket_name}/{pptx_key}")

        s3 = boto3.client("s3")
        s3.download_file(bucket_name, pptx_key, local_path)

        logging.info(f"PPTX template downloaded successfully → {local_path}")

        return True

    except Exception as e:
        logging.error(f"Error downloading PPTX template: {e}")
        return False
