import logging
import sys
from datetime import datetime
from config import LOGS_DIR

# Global log file
log_filename = LOGS_DIR / f"app_{datetime.now().strftime('%Y%m%d')}.log"

formatter = logging.Formatter(
    fmt="[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# File handler
file_handler = logging.FileHandler(log_filename, encoding="utf-8")
file_handler.setFormatter(formatter)
file_handler.setLevel(logging.DEBUG)

# Console handler
console_handler = logging.StreamHandler(sys.stdout)
console_handler.setFormatter(formatter)
console_handler.setLevel(logging.INFO)

# Root logger
root_logger = logging.getLogger("AINewsStudio")
root_logger.setLevel(logging.DEBUG)
if not root_logger.handlers:
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

def get_logger(name: str) -> logging.Logger:
    return root_logger.getChild(name)
