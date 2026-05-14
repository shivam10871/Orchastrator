import logging
import datetime
import os
import json
import time
import shared_config
from config_loader import load_config

# Must be set before importing any module that reads shared_config.CONFIG at module level
shared_config.CONFIG = load_config()

from do_healthCheck import run_rhino_status
from download_s3_folder import download_s3_folder
from download_latest_gh_script import download_latest_gh_script
from download_pptx_template import download_pptx_template
from upload_logs import upload_logs_to_s3
from run_partanalyzer import run_partanalyzer
from do_callback import send_zips_to_callback
from delete_files import delete_files
from update_dynamoDb import store_order_instance, update_orchestrator_step
from terminate_instance import call_post_lambda


def setup_logging() -> str:
    log_dir = shared_config.CONFIG["LOG_DIR"]
    os.makedirs(log_dir, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = os.path.join(log_dir, f"orchestrator_{timestamp}.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        handlers=[logging.FileHandler(log_path, encoding="utf-8")]
    )
    return timestamp


def main():
    timestamp = setup_logging()
    logging.info("🚀 Starting orchestration process in the latest version")
    logging.info(f"Loaded config environment: {shared_config.CONFIG.get('ENV', 'unknown')}")

    # Load user data
    user_data_path = r"C:\GenicSystems\user_data.json"
    try:
        with open(user_data_path, "r", encoding="utf-8-sig") as f:
            user_data = json.load(f)
        order_id = user_data.get("order_ID")
        callback_url = user_data.get("CallbackUrl")
        steps_cfg = user_data.get("steps", {})
        run_part_url = user_data.get("RunPartAnalyzerUrl")
        file_upload_url = user_data.get("fileUploadURL")
        chunk_size = int(user_data.get("chunkSize", "10000000"))
        logging.info(f"chunk size {chunk_size}")
        if not order_id or not callback_url:
            raise ValueError("Missing orderId or CallbackUrl in user_data.json")
        if not run_part_url:
            raise ValueError("Missing run_part_url in user_data.json")
        if not file_upload_url:
            file_upload_url = "https://te.partanalyzer.com/fileupload"

        # Reload config based on env declared in user_data.json
        orch_env = user_data.get("orch_env", "test")
        shared_config.CONFIG = load_config(orch_env)
        logging.info(f"Config reloaded for environment: {orch_env}")

    except Exception:
        logging.exception(" Failed to load or parse user_data.json")
        orch_env = "test"

    # --------------------
    # Download scripts and templates
    # --------------------
    if orch_env == "prod":
        if not download_latest_gh_script():
            logging.error("failed to download the latest ghscript")
        if not download_pptx_template():
            logging.error("failed to download the pptx template")
    else:
        if not download_s3_folder():
            logging.error("Failed to download one or more files from the S3 folder")

    # --------------------
    # Rhino Compute Healthcheck
    # --------------------
    if steps_cfg.get("healthcheck", True):
        max_retries = 10
        for attempt in range(1, max_retries + 1):
            logging.info(f" Healthcheck attempt {attempt} of {max_retries}")
            if run_rhino_status(timestamp=timestamp):
                logging.info(" Rhino status is OK !! from new setup !!")
                update_orchestrator_step(order_id, "Healthcheck", "healthy")
                break
            if attempt < max_retries:
                time.sleep(10)
        else:
            logging.error(" Rhino status did not become OK after retries. Exiting.")
            update_orchestrator_step(order_id, "Healthcheck", "unhealthy")
            return
    else:
        logging.info(" Skipping healthcheck step as per configuration")

    # --------------------
    # Call part analyzer
    # --------------------
    result = False
    if steps_cfg.get("part_analyzer", True):
        try:
            result = run_partanalyzer(timestamp=timestamp, url=run_part_url)
            logging.info(" Part analyzer completed with result: %s", result)
            update_orchestrator_step(order_id, "Gh script", "script passed")
        except Exception:
            result = False
            logging.exception(" Exception while calling part analyzer")
            update_orchestrator_step(order_id, "Gh script", "script failed")
    else:
        logging.info(" Skipping part_analyzer step")

    # --------------------
    # Upload output files to callback URL
    # --------------------
    if steps_cfg.get("upload_callback", True):
        try:
            send_zips_to_callback(order_id, callback_url, file_upload_url, chunk_size)
            logging.info(" Output files uploaded successfully")
            update_orchestrator_step(order_id, "Result files", "uploaded sucessfully")
        except Exception:
            logging.exception(" Error during file upload")
            update_orchestrator_step(order_id, "Result files", "upload failed")
    else:
        logging.info(" Skipping upload_callback step")

    # --------------------
    # Delete output folder
    # --------------------
    if steps_cfg.get("delete_files", False):
        try:
            delete_files(order_id)
            logging.info(" Output files deleted successfully")
        except Exception:
            logging.exception(" Error during file cleanup")
    else:
        logging.info(" Skipping delete_files step")

    # --------------------
    # Update DynamoDB with compute result
    # --------------------
    if steps_cfg.get("update_dynamo", True):
        try:
            store_order_instance(order_id=order_id, status="completed", compute_result={"success": result})
            logging.info(" Result stored in DynamoDB")
        except Exception:
            logging.exception(" Failed to store result to DynamoDB")
    else:
        logging.info(" Skipping update_dynamo step")

    # --------------------
    # Upload logs to S3
    # --------------------
    if steps_cfg.get("upload_logs", True):
        try:
            upload_logs_to_s3(order_id)
            logging.info(" Logs uploaded to S3 successfully")
        except Exception:
            logging.exception(" Failed to upload logs to S3")
    else:
        logging.info(" Skipping upload_logs step")

    # --------------------
    # Terminate instance
    # --------------------
    if steps_cfg.get("terminate_instance", True):
        try:
            call_post_lambda(order_id)
            logging.info(" Post-lambda termination called successfully")
        except Exception:
            logging.exception(" Post-lambda call failed")
    else:
        logging.info(" Skipping terminate_instance step")

    logging.info("✅✅ Orchestration process completed.")


if __name__ == "__main__":
    main()
