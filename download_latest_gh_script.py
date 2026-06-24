import os
import logging
import boto3
import shared_config


def download_latest_gh_script() -> bool:
    """
    Downloads the latest version of the GH script from an S3 bucket that has versioning enabled.
    It automatically selects the version where IsLatest=True.
    """
    bucket_name = shared_config.CONFIG["GH_SCRIPT_BUCKET"]
    script_key = shared_config.CONFIG["GH_SCRIPT_KEY"]
    download_dir = shared_config.CONFIG["DOWNLOAD_DIR"]

    try:
        os.makedirs(download_dir, exist_ok=True)
        local_path = os.path.join(download_dir, script_key)
        s3 = boto3.client("s3")
        logging.info(f":magnifying_glass: Checking S3 for latest GH script: s3://{bucket_name}/{script_key}")
        # Get all versions of the script
        response = s3.list_object_versions(Bucket=bucket_name, Prefix=script_key)
        versions = response.get("Versions", [])
        if not versions:
            logging.error(":x: No versions found for GH script in S3.")
            return False
        # Find the version where IsLatest = True
        latest_version = next((v for v in versions if v.get("IsLatest")), None)
        logging.info(f":latest_ve3rsion{latest_version}")
        if not latest_version:
            logging.error(":x: Could not find a version with IsLatest=True.")
            return False
        version_id = latest_version["VersionId"]
        logging.info(f":inbox_tray: Downloading GH script (VersionId: {version_id}) → {local_path}")
        # Download that version
        s3.download_file(
            bucket_name,
            script_key,
            local_path,
            ExtraArgs={"VersionId": version_id}
        )
        logging.info(":white_tick: GH script downloaded successfully.")
        return True
    except Exception as e:
        logging.error(f":x: Error downloading GH script: {e}")
        return False
