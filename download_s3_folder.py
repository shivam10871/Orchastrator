import os
import logging
import boto3
from shared_config import CONFIG

bucket_name = CONFIG["GH_SCRIPT_BUCKET"]
folder_prefix = CONFIG["GH_SCRIPT_PREFIX"]
scripts_dir = CONFIG["SCRIPTS_DIR"]


def download_s3_folder(
    bucket_name: str = bucket_name,
    folder_prefix: str = folder_prefix,
    scripts_dir: str = scripts_dir,
) -> bool:
    """
    Downloads the entire S3 folder (folder_prefix) into scripts_dir,
    preserving the S3 folder structure.
    e.g. s3://bucket/te-test/file.gh → scripts_dir/te-test/file.gh
    Each file is downloaded at its IsLatest version (requires bucket versioning).
    """
    try:
        s3 = boto3.client("s3")
        logging.info(f"Listing objects in s3://{bucket_name}/{folder_prefix}")

        paginator = s3.get_paginator("list_objects_v2")
        object_keys = []
        for page in paginator.paginate(Bucket=bucket_name, Prefix=folder_prefix):
            for obj in page.get("Contents", []):
                key = obj["Key"]
                # Skip folder placeholder objects
                if key == folder_prefix or key.endswith("/"):
                    continue
                object_keys.append(key)

        if not object_keys:
            logging.error(f"No objects found in s3://{bucket_name}/{folder_prefix}")
            return False

        logging.info(f"Found {len(object_keys)} object(s) to download.")
        overall_success = True

        for key in object_keys:
            # Preserve folder structure: te-test/file.gh → scripts_dir/te-test/file.gh
            relative_path = key.replace("/", os.sep)
            local_path = os.path.join(scripts_dir, relative_path)
            os.makedirs(os.path.dirname(local_path), exist_ok=True)

            # Resolve the IsLatest version for this object
            version_response = s3.list_object_versions(Bucket=bucket_name, Prefix=key)
            versions = version_response.get("Versions", [])

            if not versions:
                logging.error(f"No versions found for s3://{bucket_name}/{key} — skipping.")
                overall_success = False
                continue

            latest_version = next((v for v in versions if v.get("IsLatest")), None)
            if not latest_version:
                logging.error(f"Could not find IsLatest version for {key} — skipping.")
                overall_success = False
                continue

            version_id = latest_version["VersionId"]
            logging.info(
                f"Downloading s3://{bucket_name}/{key} "
                f"(VersionId: {version_id}) → {local_path}"
            )

            s3.download_file(
                bucket_name,
                key,
                local_path,
                ExtraArgs={"VersionId": version_id},
            )
            logging.info(f"Downloaded {key} successfully.")

        return overall_success

    except Exception as e:
        logging.error(f"Error downloading S3 folder s3://{bucket_name}/{folder_prefix}: {e}")
        return False
