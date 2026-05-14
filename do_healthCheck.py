import requests
import logging
import os
from typing import Optional
import shared_config
def run_rhino_status(
    timestamp: Optional[str] = None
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
    logger = logging.getLogger("healthcheck")

    url = "http://localhost:80/healthcheck"
    headers = {"RhinoComputeKey": "5acd0b06-ceaf-4db5-aefe-20eeb3a263c5"}

    try:
        logger.info("Calling healthcheck API: %s", url)
       
        # Connect timeout = 5 sec, Read timeout = 100000 sec
        resp = requests.get(url, headers=headers, timeout=(5, 100000))

        if resp.status_code == 200:
            logger.info("status is OK")
            return True
        else:
            logger.warning(
                "status is not running",
                resp.status_code, resp.text[:500]
            )

    except requests.Timeout as e:
        logger.error("Timeout during healthcheck API call: %s", e)
    except requests.RequestException as e:
        logger.exception("Request error during healthcheck API call: %s", e)
    except Exception as e:
        logger.exception("Unexpected error: %s", e)

    logger.error("healthcheck API call failed")

    return False
