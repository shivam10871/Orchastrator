import boto3
import logging
import sys
import shared_config
from botocore.exceptions import ClientError
import botocore
from datetime import datetime, UTC

logger = logging.getLogger(__name__)


def _get_table():
    """Create DynamoDB table resource from the current shared_config."""
    cfg = shared_config.CONFIG
    try:
        session = boto3.Session()
        credentials = session.get_credentials()
        if not credentials:
            logger.error("AWS credentials not found.")
            sys.exit(1)
        region = cfg["AWS_REGION"]
        if not region:
            logger.error("AWS region not set.")
            sys.exit(1)
        dynamodb = session.resource("dynamodb", region_name=region)
        return dynamodb.Table(cfg["DYNAMODB_TABLE"])
    except botocore.exceptions.BotoCoreError as e:
        logger.error(f"Boto3 initialization error: {e}")
        sys.exit(1)


def store_order_instance(order_id: str, compute_result=None, status: str = None) -> bool:
    table = _get_table()
    dynamodb_table = shared_config.CONFIG["DYNAMODB_TABLE"]
    try:
        update_expr = "SET updatedAt = :ts"
        expr_attr_values = {":ts": datetime.now(UTC).isoformat()}
        expr_attr_names = {}

        if compute_result is not None:
            update_expr += ", computeResult = :cr"
            expr_attr_values[":cr"] = compute_result

        if status is not None:
            update_expr += ", #s = :s"
            expr_attr_names["#s"] = "status"
            expr_attr_values[":s"] = status

        kwargs = {
            "Key": {"orderId": str(order_id)},
            "UpdateExpression": update_expr,
            "ExpressionAttributeValues": expr_attr_values
        }
        if expr_attr_names:
            kwargs["ExpressionAttributeNames"] = expr_attr_names

        table.update_item(**kwargs)

        logger.info(f"✅ Updated computeResult for orderId={order_id} in {dynamodb_table}")
        return True

    except ClientError as e:
        logger.error(f"❌ DynamoDB ClientError for orderId={order_id}: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Unexpected error updating result for orderId={order_id}: {e}")
        return False


def update_orchestrator_step(order_id: str, step_name: str, step_status: str, details: dict = None) -> bool:
    table = _get_table()
    try:
        ts = datetime.now(UTC).isoformat()
        update_expr = "SET updatedAt = :ts, #steps.#stepName = :stepData"
        expr_attr_names = {"#steps": "steps", "#stepName": step_name}
        expr_attr_values = {
            ":ts": ts,
            ":stepData": {
                "status": step_status,
                "details": details or {},
                "updatedAt": ts
            }
        }

        table.update_item(
            Key={"orderId": str(order_id)},
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_attr_names,
            ExpressionAttributeValues=expr_attr_values
        )

        logger.info(f"🔄 Step '{step_name}' updated to '{step_status}' for orderId={order_id}")
        return True

    except ClientError as e:
        logger.error(f"❌ DynamoDB ClientError while updating step '{step_name}' for orderId={order_id}: {e}")
        return False
    except Exception as e:
        logger.error(f"❌ Unexpected error while updating step '{step_name}' for orderId={order_id}: {e}")
        return False


if __name__ == "__main__":
    order_id = "Test123"
    compute_result = {"success": True}
    store_order_instance(order_id, compute_result)
