import cv2
import numpy as np


def create_synthetic_vehicle_card() -> np.ndarray:
    """
    Creates a synthetic BGR image representing an Iranian Vehicle Registration Card.
    This includes some text lines simulating fields.
    """
    # Create a light gray background (standard card layout)
    card = np.ones((400, 600, 3), dtype=np.uint8) * 240

    # Draw border
    cv2.rectangle(card, (10, 10), (590, 390), (180, 180, 180), 3)

    # Add some green elements to make it look like a vehicle card
    cv2.rectangle(card, (15, 15), (585, 50), (46, 139, 87), -1)

    # Add simulated field title texts (using English/Persian characters)
    # VIN section
    # Left column: VIN, Color, Usage, Model
    # Right column: EngineNumber, ChassisNumber, Fuel, Capacity
    cv2.putText(card, "VIN: IRAN1234567890ABC", (20, 320), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(card, "COLOR: SEFID", (20, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(card, "USAGE: SHAKHSI", (20, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(card, "MODEL: 1399", (20, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

    cv2.putText(card, "ENGINE: 124890123", (340, 180), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(card, "CHASSIS: 987654321", (340, 220), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(card, "FUEL: BENZIN", (340, 100), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.putText(card, "CAPACITY: 5", (340, 140), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)

    cv2.putText(card, "SERIAL: 123456", (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
    cv2.putText(card, "BARCODE: 998877", (340, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)

    return card


def create_dirty_scene_image() -> np.ndarray:
    """
    Creates a larger background scene with a rotated card placed inside to test detection,
    deskewing, and cropping.
    """
    scene = np.ones((800, 1000, 3), dtype=np.uint8) * 100 # Dark background (table)
    card = create_synthetic_vehicle_card()

    # Rotate the card
    h, w = card.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, 12.0, 1.0) # 12 degrees rotation
    rotated_card = cv2.warpAffine(card, M, (w, h), borderValue=(100, 100, 100))

    # Paste card onto the scene
    scene[150:150+h, 200:200+w] = rotated_card
    return scene
