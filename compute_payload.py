"""
Utility to write payload files to input directory.
"""
import os
import requests
import logging
import base64
from typing import Optional
from config import INPUT_FILES_DIR

def write_payload_files(step_code: str, binaryjsonrar: str, psdb64: str) -> None:
    os.makedirs(INPUT_FILES_DIR, exist_ok=True)
    with open(os.path.join(INPUT_FILES_DIR, "geometry.step.b64.txt"), "w", encoding="utf-8") as f:
        f.write(step_code)
    with open(os.path.join(INPUT_FILES_DIR, "params.json"), "w", encoding="utf-8") as f:
        f.write(binaryjsonrar)
    with open(os.path.join(INPUT_FILES_DIR, "pdfInput.txt"), "w", encoding="utf-8") as f:
        f.write(psdb64)


def log_encoded(message: str, timestamp: str = None):
    log_dir = r"C:\GenicSystems\logs"
    if timestamp is None:
        encoded_log_path = os.path.join(log_dir, "encoded.log")
    else:
        encoded_log_path = os.path.join(log_dir, f"encoded_{timestamp}.log")
    with open(encoded_log_path, "a", encoding="utf-8") as f:
        f.write(message + "\n")

log_dir = r"C:\GenicSystems\logs"
os.makedirs(log_dir, exist_ok=True)

def read_files_from_urls(request: dict, timestamp: str = None) -> list[Optional[str]]:

    def fetch_file(url: str) -> Optional[bytes]:
        try:
            logging.info(f"Downloading file from URL: {url}")
            response = requests.get(url)
            response.raise_for_status()
            logging.info(f"Downloaded {len(response.content)} bytes from {url}")
            return response.content
        except Exception as e:
            logging.exception(f"Failed to download from {url}: {e}")
            return None

    step_b64 = json_raw = pdf_b64 = None

    # STEP file → base64
    if step_url := request.get("binarySTEP_URL"):
        if step_bytes := fetch_file(step_url):
            step_b64 = base64.b64encode(step_bytes).decode("utf-8")
            logging.info("STEP file successfully converted to base64. Encoded: %s", step_b64)
            log_encoded(f"STEP base64: {step_b64}", timestamp=timestamp)

    # JSON file → raw string
    if json_url := request.get("binaryJSON_URL"):
        if json_bytes := fetch_file(json_url):
            try:
                json_raw = json_bytes.decode("utf-8")
                logging.info("JSON file successfully decoded as string. Decoded: %s", json_raw)
                log_encoded(f"JSON string: {json_raw}", timestamp=timestamp)
            except UnicodeDecodeError as e:
                logging.exception(f"Failed to decode JSON file: {e}", json_raw)

    # PDF file → base64
    if pdf_url := request.get("binaryPDF_URL"):
        if pdf_bytes := fetch_file(pdf_url):
            pdf_b64 = base64.b64encode(pdf_bytes).decode("utf-8")
            logging.info("PDF file successfully converted to base64. Encoded: %s", pdf_b64)
            log_encoded(f"PDF base64: {pdf_b64}", timestamp=timestamp)

    # Write payload files to input directory
    write_payload_files(step_b64 or "", json_raw or "", pdf_b64 or "")

    return [step_b64, json_raw, pdf_b64]
