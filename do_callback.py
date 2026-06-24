import os
import base64
import logging
import requests
import json
import shared_config

BUBBLE_BEARER_TOKEN = "3bafffbc5e9ce94294a54e602d613c14"


def send_zips_to_callback(orderid: str, callback_url: str, file_upload_url: str, chunk_size: int) -> None:
    """
    Upload a combined ZIP file from OUTPUT_FILES_DIR to Bubble fileupload endpoint,
    then notify the callback URL with either success or failure status.
    Also reads modelStatus from the JSON file in the same folder.
    """

    folder = shared_config.CONFIG["OUTPUT_FILES_DIR"]
    logging.info("Processing ZIP + JSON for orderID %s from %s", orderid, folder)

    status = "failed"
    model_status: str | None = None  # to capture from JSON
    uploaded_parts_url = []
    file_size = 0
    cc= None
    wta = None
    directGate= None
    try:
        # Read modelStatus from JSON file (if exists)
        json_files = [f for f in os.listdir(folder) if f.lower().endswith(".json")]
        if json_files:
            json_path = os.path.join(folder, json_files[0])  # take first JSON
            try:
                with open(json_path, "r", encoding="utf-8") as jf:
                    data = json.load(jf)
                    model_status = data.get("status")
                    wta = data.get("WTA")
                    cc = data.get("CC")
                    directGate = data.get("DirectGate")  # get "status" from JSON
                    logging.info("Read modelStatus='%s' from %s", model_status, json_files[0])
            except Exception as e:
                logging.warning("Could not read JSON file %s: %s", json_files[0], e)
        else: 
            model_status = "server error"
        # Ensure folder exists
        if not os.path.exists(folder):
            logging.warning("Output folder %s does not exist", folder)
        else:
            # Find zip files
            zip_files = [f for f in os.listdir(folder) if f.lower().endswith(".zip")]
            if not zip_files:
                logging.warning("No ZIP files found in %s", folder)
                model_status = "server error"
            else:
                filename = zip_files[0]  # assume only one combined zip
                file_path = os.path.join(folder, filename)
                file_size = os.path.getsize(file_path)

                with open(file_path, "rb") as f:
                    # Base64 encode the entire file once
                    content_full = base64.b64encode(f.read()).decode("utf-8")
                    # content_full = f.read()

                # Split the encoded string into chunks
                chunks = [
                    content_full[i:i+chunk_size]
                    for i in range(0, len(content_full), chunk_size)
                ]
                logging.info(f"File size: {file_size} bytes, encoded length {len(content_full)}, will be uploaded in {len(chunks)} parts of {chunk_size} chars each.")

                for part_number, part in enumerate(chunks):
                    upload_payload = {
                        "contents": part,
                        "name": f"{filename}_part{part_number}",
                        "private": True,
                        "attach_to": orderid
                    }

                    upload_resp = None
                    for attempt in range(1, 3):
                        try:
                            logging.info(f"Uploading base64 part {part_number+1}/{len(chunks)} attempt {attempt}...")
                            upload_resp = requests.post(
                                file_upload_url,
                                json=upload_payload,
                                headers={"Content-Type": "application/json"},
                            )
                            if upload_resp.status_code == 200:
                                file_url = upload_resp.text.strip().strip('"')
                                if file_url.startswith("//"):
                                    file_url = "https:" + file_url
                                uploaded_parts_url.append(file_url)
                                logging.info(f"Uploaded part {part_number}: {file_url}")
                                break
                            else:
                                logging.error(f"Failed to upload part {part_number}: {upload_resp.text}")
                        except Exception as e:
                            logging.error(f"Exception during upload of part {part_number}: {e}")

                if len(uploaded_parts_url) == len(chunks):
                    status = "success"
                    logging.info(f"All {len(chunks)} parts uploaded successfully.")
                else:
                    status = "failed"
                    logging.error(f"Only {len(uploaded_parts_url)} parts uploaded out of expected {len(chunks)}. Marking as failed.")

    except Exception as e:
        logging.exception("❌ Exception while uploading ZIP: %s", e)

    # If JSON didn’t provide status, fall back to default
    if not model_status:
        model_status = "healthy" if status == "success" else "unhealthy"

    status_label, note = classify_failure(status, model_status)

    # Always send callback
    callback_payload = {
        "status": status_label,
        "orderID": orderid,
        "polymerAbbreviation": "TBD" if status == "success" else None,
        "modelStatus": model_status,
        "CombinedZIP": None,
        "CombinedZIP_Name": filename if status == "success" else "",
        "CombinedZIP_URL": uploaded_parts_url,
        "Note": note,
        "fileSize":file_size,
        "cc": cc,
        "wta": wta,
        "directGate": directGate
    }
    logging.info("Sending callback to %s with payload: %s", callback_url, callback_payload)
    try:
        callback_resp = requests.post(
            callback_url,
            json=callback_payload,
            headers={
                "Authorization": f"Bearer {BUBBLE_BEARER_TOKEN}",
                "Content-Type": "application/json",
            },
        )
        logging.info("Callback response: Status %d, Body: %s",
                     callback_resp.status_code, callback_resp.text)
    except Exception as e:
        logging.exception("❌ Exception while sending callback: %s", e)

def classify_failure(status: str, model_status: str | None) -> tuple[str, str]:

    if status == "failed":
        if model_status == "unhealthy":
            return (
                "Invalid STEP",
                "Your file couldn’t be processed. Please check the STEP file and try again."
            )
        else:
            return (
                "Server error",
                "We couldn’t complete this run due to a server issue. "
                "Our team was informed and we work on the remedy. Please try again later."
            )
    return ("Success", "")

if __name__ == "__main__":
    import sys
    if len(sys.argv) == 3:
        orderid = sys.argv[1]
        callback_url = sys.argv[2]
        file_upload_url = os.environ.get("FILE_UPLOAD_URL") or input("Enter file upload URL: ")
        chunk_size = int(os.environ.get("CHUNK_SIZE") or input("Enter chunk size (e.g., 1000000): "))
    else:
        orderid = os.environ.get("ORDERID") or input("Enter orderid: ")
        callback_url = os.environ.get("CALLBACK_URL") or input("Enter callback URL: ")
        file_upload_url = os.environ.get("FILE_UPLOAD_URL") or input("Enter file upload URL: ")
        chunk_size = int(os.environ.get("CHUNK_SIZE") or input("Enter chunk size (e.g., 1000000): "))

    send_zips_to_callback(orderid, callback_url, file_upload_url, chunk_size)
