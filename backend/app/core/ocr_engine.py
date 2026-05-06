import io
from typing import Tuple, Optional
from PIL import Image
import numpy as np

try:
    from rapidocr_onnxruntime import RapidOCR
    _rapidocr = RapidOCR()
except Exception:
    _rapidocr = None

_easyocr = None

def _get_easyocr():
    """Lazy-load EasyOCR to avoid CUDA initialization in parent Celery process."""
    global _easyocr
    if _easyocr is None:
        try:
            import easyocr
            _easyocr = easyocr.Reader(['en', 'vi'])
        except Exception:
            _easyocr = None
    return _easyocr


def ocr_image(image: Image.Image) -> Tuple[str, float]:
    """OCR an image. Returns (text, confidence)."""
    img_array = np.array(image)

    # Try RapidOCR first
    if _rapidocr is not None:
        try:
            result = _rapidocr(img_array)
            if result and result[0]:
                texts = []
                total_conf = 0.0
                count = 0
                for line in result[0]:
                    if len(line) >= 2:
                        texts.append(line[1])
                        if len(line) >= 3:
                            total_conf += line[2]
                            count += 1
                text = "\n".join(texts)
                confidence = total_conf / count if count > 0 else 0.0
                if confidence >= 0.7:
                    return text, confidence
        except Exception:
            pass

    # Fallback to EasyOCR
    easyocr_reader = _get_easyocr()
    if easyocr_reader is not None:
        try:
            result = easyocr_reader.readtext(img_array)
            texts = []
            total_conf = 0.0
            count = 0
            for r in result:
                texts.append(r[1])
                total_conf += r[2]
                count += 1
            text = "\n".join(texts)
            confidence = total_conf / count if count > 0 else 0.0
            return text, confidence
        except Exception:
            pass

    return "", 0.0


def ocr_image_bytes(image_bytes: bytes) -> Tuple[str, float]:
    image = Image.open(io.BytesIO(image_bytes))
    return ocr_image(image)
