
import logging
import requests
import shared_config


def call_post_lambda(orderid: str) -> None:
    terminate_instance_url = shared_config.CONFIG["POST_LAMBDA_URL"]
    logging.info("Calling post Lambda function for orderid %s", orderid)
    try:
        # Send POST request to termination endpoint
        url = terminate_instance_url
        payload = {"orderId": orderid}
        response = requests.post(url, json=payload)
        logging.info("TerminateComputeInstance response: %s", response.text)
        response.raise_for_status()
        logging.info("Post Lambda function logic executed successfully.")
    except Exception as e:
        logging.info("Exception in call_post_lambda: %s", e)
        raise
