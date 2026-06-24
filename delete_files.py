"""
Step 5: Delete entire output folder for the given orderid.
"""
import os
import shutil
import logging
import shared_config


def delete_files(orderid: str) -> None:
    OUTPUT_FILES_DIR = shared_config.CONFIG["OUTPUT_FILES_DIR"]
    folder = os.path.join(OUTPUT_FILES_DIR, orderid)
    logging.info("🧹 Deleting entire output folder for orderid %s: %s", orderid, folder)

    try:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            logging.info("✅ Successfully deleted folder: %s", folder)
        else:
            logging.warning("⚠️ Folder %s does not exist. Skipping.", folder)
    except Exception as e:
        logging.exception("❌ Exception while deleting output folder %s: %s", folder, e)
        raise
