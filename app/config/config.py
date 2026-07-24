import logging
import sys
import uuid
from typing import Any, Dict, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # General / API
    APP_NAME: str = "Document AI OCR Microservice"
    APP_VERSION: str = "1.0.0"
    DEBUG_MODE: bool = False
    DEBUG_DIR: str = "/tmp/ocr_debug"

    # Port / Host
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Pipeline Thresholds
    CONFIDENCE_THRESHOLD: float = 0.30

    # Preprocessing Configs
    RESIZE_WIDTH: int = 1200
    DENOISE_H: float = 3.0
    CLAHE_CLIP: float = 2.0
    CLAHE_GRID: int = 8
    SHARPEN_ALPHA: float = 1.5
    SHARPEN_BETA: float = -0.5

    # Card Detection Configs
    MIN_CARD_AREA_RATIO: float = 0.1
    MAX_CARD_AREA_RATIO: float = 0.98

    # OCR Configs
    OCR_LANG: str = "fa"  # Use persian/arabic or both
    OCR_USE_ANGLE_CLS: bool = True


settings = Settings()


class StructuredLogger:
    """
    Structured logger that does not print/log any sensitive document contents.
    Provides standard helper fields and timings formatting.
    """
    def __init__(self, name: str = "ocr-microservice"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        if not self.logger.handlers:
            handler = logging.StreamHandler(sys.stdout)
            formatter = logging.Formatter(
                '{"timestamp": "%(asctime)s", "name": "%(name)s", "level": "%(levelname)s", "message": %(message)s}'
            )
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

    def log(self, level: str, msg: str, extra: Optional[Dict[str, Any]] = None):
        import json
        payload = {"message_text": msg}
        if extra:
            # Prevent logging of rawText or structured field values
            sanitized_extra = {}
            for k, v in extra.items():
                if k in ("rawText", "raw_text", "value", "text", "fields"):
                    sanitized_extra[k] = "[REDACTED_SENSITIVE]"
                else:
                    sanitized_extra[k] = v
            payload.update(sanitized_extra)

        # Serialize the message to json string
        try:
            msg_json = json.dumps(payload, ensure_ascii=False)
        except Exception:
            msg_json = json.dumps({"message_text": msg, "error": "serialization_failed"})

        if level.upper() == "INFO":
            self.logger.info(msg_json)
        elif level.upper() == "WARNING":
            self.logger.warning(msg_json)
        elif level.upper() == "ERROR":
            self.logger.error(msg_json)
        else:
            self.logger.debug(msg_json)

    def info(self, msg: str, extra: Optional[Dict[str, Any]] = None):
        self.log("INFO", msg, extra)

    def warning(self, msg: str, extra: Optional[Dict[str, Any]] = None):
        self.log("WARNING", msg, extra)

    def error(self, msg: str, extra: Optional[Dict[str, Any]] = None):
        self.log("ERROR", msg, extra)


logger = StructuredLogger()
