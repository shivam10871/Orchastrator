import requests
import logging
import os
import time
from typing import Optional
import shared_config

def run_partanalyzer(
    timestamp: Optional[str] = None,
    max_retries: int = 8,
    url: str = None
) -> bool:
    # logging
    log_dir = shared_config.CONFIG["LOG_DIR"]
    os.makedirs(log_dir, exist_ok=True)
    log_path = os.path.join(log_dir, f"compute{timestamp}.log" if timestamp else "compute.log")
    if not logging.getLogger().hasHandlers():
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            handlers=[logging.FileHandler(log_path, encoding="utf-8")]
        )
    logger = logging.getLogger("partanalyzer")

    base_url = "http://localhost:80"
    if url:
        full_url = f"{base_url.rstrip('/')}/{url.lstrip('/')}"
    else:
        full_url = f"{base_url}/partanalyzer/runpartanalyzerv4"
    headers = {"RhinoComputeKey": "5acd0b06-ceaf-4db5-aefe-20eeb3a263c5"}
    payload = []
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("Attempt %d/%d: Calling partanalyzer API %s", attempt, max_retries, full_url)
            # Connect timeout = 5 sec, Read timeout = 100000 sec
            resp = requests.post(full_url, json=payload, headers=headers, timeout=(5, 100000))

            if resp.status_code == 200:
                logger.info("partanalyzer API call succeeded on attempt %d", attempt)
                return True
            else:
                logger.warning(
                    "partanalyzer API call failed (attempt %d/%d) with status %d. Body: %s",
                    attempt, max_retries, resp.status_code, resp.text[:500]
                )

        except requests.Timeout as e:
            logger.error("⏱️ Timeout on attempt %d/%d: %s", attempt, max_retries, e)
        except requests.RequestException as e:
            logger.exception("⚠️ Request error on attempt %d/%d: %s", attempt, max_retries, e)
        except Exception as e:
            logger.exception("💥 Unexpected error on attempt %d/%d: %s", attempt, max_retries, e)

        # retry backoff before next attempt
        if attempt < max_retries:
            sleep_time = 2 ** (attempt - 1)  # 1s, 2s, 4s backoff
            logger.info("Retrying in %d seconds...", sleep_time)
            time.sleep(sleep_time)

    logger.error("partanalyzer API call failed after %d attempts", max_retries)
    return False
