import cv2
import numpy as np
import math
from typing import Tuple, Optional, Dict, Any
from app.config.config import settings, logger


class ImagePreprocessor:
    @staticmethod
    def resize_image(image: np.ndarray, width: int = None) -> np.ndarray:
        if width is None:
            width = settings.RESIZE_WIDTH
        h, w = image.shape[:2]
        if w <= width:
            return image
        aspect_ratio = h / w
        new_height = int(width * aspect_ratio)
        return cv2.resize(image, (width, new_height), interpolation=cv2.INTER_AREA)

    @staticmethod
    def to_grayscale(image: np.ndarray) -> np.ndarray:
        if len(image.shape) == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        return image

    @staticmethod
    def denoise(image: np.ndarray, h: float = None) -> np.ndarray:
        if h is None:
            h = settings.DENOISE_H
        # Expects grayscale or color
        if len(image.shape) == 2:
            return cv2.fastNlMeansDenoising(image, h=h)
        else:
            return cv2.fastNlMeansDenoisingColored(image, h=h, hColor=h)

    @staticmethod
    def apply_clahe(image: np.ndarray, clip_limit: float = None, grid_size: int = None) -> np.ndarray:
        if clip_limit is None:
            clip_limit = settings.CLAHE_CLIP
        if grid_size is None:
            grid_size = settings.CLAHE_GRID
        gray = ImagePreprocessor.to_grayscale(image)
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=(grid_size, grid_size))
        return clahe.apply(gray)

    @staticmethod
    def sharpen(image: np.ndarray, alpha: float = None, beta: float = None) -> np.ndarray:
        if alpha is None:
            alpha = settings.SHARPEN_ALPHA
        if beta is None:
            beta = settings.SHARPEN_BETA
        # Use simple unsharp mask
        blurred = cv2.GaussianBlur(image, (0, 0), 3)
        sharpened = cv2.addWeighted(image, alpha, blurred, beta, 0)
        return sharpened

    @staticmethod
    def adaptive_threshold(image: np.ndarray) -> np.ndarray:
        gray = ImagePreprocessor.to_grayscale(image)
        return cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
        )

    @staticmethod
    def deskew_and_detect_angle(image: np.ndarray) -> Tuple[np.ndarray, float]:
        """
        Determines skew angle and rotates image to deskew.
        Uses Radon/Hough transform-like projection profile or minAreaRect on binary image.
        """
        gray = ImagePreprocessor.to_grayscale(image)
        # Apply threshold to invert (white text on black background)
        thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]

        # Find coordinates of all thresholded pixels
        coords = np.column_stack(np.where(thresh > 0))
        if len(coords) == 0:
            return image, 0.0

        angle = cv2.minAreaRect(coords)[-1]
        # Adjust angle to be between -45 and 45
        if angle < -45:
            angle = -(90 + angle)
        elif angle > 45:
            angle = 90 - angle
        else:
            angle = -angle

        # If angle is negligible, don't rotate
        if abs(angle) < 0.5:
            return image, 0.0

        h, w = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        return rotated, angle

    @staticmethod
    def perspective_transform(image: np.ndarray, pts: np.ndarray) -> np.ndarray:
        """
        Applies a perspective transform on a 4-point polygon to obtain a bird's-eye view.
        pts must be a numpy array of shape (4, 2).
        """
        # Order points: top-left, top-right, bottom-right, bottom-left
        rect = np.zeros((4, 2), dtype="float32")
        s = pts.sum(axis=1)
        rect[0] = pts[np.argmin(s)]
        rect[2] = pts[np.argmax(s)]

        diff = np.diff(pts, axis=1)
        rect[1] = pts[np.argmin(diff)]
        rect[3] = pts[np.argmax(diff)]

        (tl, tr, br, bl) = rect

        # Compute width of new image
        width_a = np.sqrt(((br[0] - bl[0]) ** 2) + ((br[1] - bl[1]) ** 2))
        width_b = np.sqrt(((tr[0] - tl[0]) ** 2) + ((tr[1] - tl[1]) ** 2))
        max_width = max(int(width_a), int(width_b))

        # Compute height of new image
        height_a = np.sqrt(((tr[0] - br[0]) ** 2) + ((tr[1] - br[1]) ** 2))
        height_b = np.sqrt(((tl[0] - bl[0]) ** 2) + ((tl[1] - bl[1]) ** 2))
        max_height = max(int(height_a), int(height_b))

        # Destination points
        dst = np.array([
            [0, 0],
            [max_width - 1, 0],
            [max_width - 1, max_height - 1],
            [0, max_height - 1]
        ], dtype="float32")

        # Get perspective transform matrix and apply it
        M = cv2.getPerspectiveTransform(rect, dst)
        warped = cv2.warpPerspective(image, M, (max_width, max_height))
        return warped


class CardDetector:
    """
    Detects the main Vehicle Registration Card boundary contour.
    Supports mobile photos, rotated cards, lighting/shadow variations.
    Falls back gracefully if card contour cannot be reliably found.
    """
    @staticmethod
    def detect_card(image: np.ndarray) -> Tuple[np.ndarray, np.ndarray, Dict[str, Any]]:
        """
        Returns:
            cropped_card: np.ndarray - Crop of the detected card (perspective corrected).
            card_polygon: np.ndarray - Polygons coordinates of the card.
            metadata: dict - Detection details.
        """
        h, w = image.shape[:2]
        image_area = w * h
        metadata = {"detected": False, "method": "fallback"}

        # Step 1: Preprocess for finding contours
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # Edge detection (Canny) combined with dilation/closing
        edged = cv2.Canny(blurred, 50, 150)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        closed = cv2.morphologyEx(edged, cv2.MORPH_CLOSE, kernel)

        # Step 2: Find contours
        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)

        card_contour = None
        for c in contours:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)

            # A registration card is 4-cornered quad
            if len(approx) == 4:
                area = cv2.contourArea(c)
                # Check if area is within configurable range
                if (settings.MIN_CARD_AREA_RATIO * image_area <= area <=
                        settings.MAX_CARD_AREA_RATIO * image_area):
                    card_contour = approx
                    break

        if card_contour is not None:
            # Found card! Apply perspective transform
            pts = card_contour.reshape(4, 2)
            try:
                cropped = ImagePreprocessor.perspective_transform(image, pts)
                metadata["detected"] = True
                metadata["method"] = "contour_quad"
                metadata["area_ratio"] = float(cv2.contourArea(card_contour) / image_area)
                return cropped, pts, metadata
            except Exception as e:
                logger.error("Perspective transform failed, falling back", extra={"error": str(e)})

        # Fallback 1: Try finding the largest contour anyway and get bounding box
        if len(contours) > 0:
            c = contours[0]
            area = cv2.contourArea(c)
            if area > (settings.MIN_CARD_AREA_RATIO * image_area):
                # Use standard bounding box or minAreaRect
                rect = cv2.minAreaRect(c)
                box = cv2.boxPoints(rect)
                pts = np.int0(box)
                try:
                    cropped = ImagePreprocessor.perspective_transform(image, pts)
                    metadata["detected"] = True
                    metadata["method"] = "min_area_rect_contour"
                    metadata["area_ratio"] = float(area / image_area)
                    return cropped, pts, metadata
                except Exception:
                    pass

        # Fallback 2: Assume whole image is the card, apply slight margin/auto-crop
        pts = np.array([
            [0, 0],
            [w - 1, 0],
            [w - 1, h - 1],
            [0, h - 1]
        ], dtype="int32")

        metadata["detected"] = False
        metadata["method"] = "full_image_fallback"
        metadata["area_ratio"] = 1.0
        return image, pts, metadata
