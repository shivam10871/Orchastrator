import os
import boto3
import logging
import shared_config


def upload_logs_to_s3(order_id, log_dir=None, bucket_name=None):
    log_dir = log_dir or shared_config.CONFIG["LOG_DIR"]
    bucket_name = bucket_name or shared_config.CONFIG["LOG_BUCKET"]
    OUTPUT_FILES_DIR = shared_config.CONFIG["OUTPUT_FILES_DIR"]

    s3 = boto3.client("s3")

    # Upload only the .txt file for this orderId from OUTPUT_FILES_DIR
    for filename in os.listdir(OUTPUT_FILES_DIR):
        if filename.startswith(f"logs_order"):
            file_path = os.path.join(OUTPUT_FILES_DIR, filename)
            if os.path.isfile(file_path):
                s3_key = f"{order_id}/{filename}"
                try:
                    s3.upload_file(file_path, bucket_name, s3_key)
                    logging.info(f"Uploaded {file_path} to s3://{bucket_name}/{s3_key}")
                except Exception as e:
                    logging.error(f"Failed to upload {file_path}: {e}")

    # Upload all other files from log_dir (system logs)
    for filename in os.listdir(log_dir):
        file_path = os.path.join(log_dir, filename)
        if os.path.isfile(file_path):
            s3_key = f"{order_id}/{filename}"
            try:
                s3.upload_file(file_path, bucket_name, s3_key)
                logging.info(f"Uploaded {file_path} to s3://{bucket_name}/{s3_key}")
            except Exception as e:
                logging.error(f"Failed to upload {file_path}: {e}")

if __name__ == "__main__":
        order_id = "Test123"
        upload_logs_to_s3(order_id)
