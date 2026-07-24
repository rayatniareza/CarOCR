from abc import ABC, abstractmethod
import numpy as np
from typing import List, Dict, Any, Tuple


class IOcrEngine(ABC):
    @abstractmethod
    def initialize(self) -> None:
        """
        Initializes the OCR engine and pre-loads any required models.
        Must be called once during application startup.
        """
        pass

    @abstractmethod
    def run_ocr(self, image: np.ndarray) -> List[Dict[str, Any]]:
        """
        Runs OCR on the given image.
        Returns:
            list of dicts containing 'text', 'confidence', 'box' (coordinates).
        """
        pass
