"""
ANNA Machine Learning Inference & Image Diagnostics Service
-----------------------------------------------------------
Supports TWO real trained ML backends (zero fabricated predictions ever):
1. TensorFlow / Keras (`.keras` or `.h5` in `ml/model/`)
2. ONNX Runtime (`.onnx` in `ml/model/`, e.g. MobileNetV2 PlantVillage 38-class)

If neither backend can load a real trained model file, falls back cleanly to
informative Demo Mode (`prediction_mode='demo_unavailable'`, `confidence=None`)
with real OpenCV/Pillow image quality & foliar color diagnostics.
"""

import json
import logging
from pathlib import Path
import numpy as np
from PIL import Image
from config import Config

logger = logging.getLogger(__name__)

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    cv2 = None
    CV2_AVAILABLE = False

try:
    import tensorflow as tf
    TF_AVAILABLE = True
except ImportError:
    tf = None
    TF_AVAILABLE = False

try:
    import onnxruntime as ort
    ORT_AVAILABLE = True
except ImportError:
    ort = None
    ORT_AVAILABLE = False


class AnnaModelService:
    def __init__(self):
        self.backend: str | None = None  # 'keras' | 'onnx' | None
        self.keras_model = None
        self.ort_session = None
        self.ort_input_name: str | None = None
        self.model_path: Path | None = None
        self.labels: list[str] = []
        self.input_size: tuple[int, int] = Config.ML_INPUT_SIZE
        self.preprocessing: str = "rescale_0_1"
        self.shortest_edge: int = 256
        self.mean = np.array([0.5, 0.5, 0.5], dtype=np.float32)
        self.std = np.array([0.5, 0.5, 0.5], dtype=np.float32)
        self.load_error: str | None = None
        self._load_attempted = False

    def _load_onnx_metadata(self):
        if Config.ML_MODEL_CONFIG_PATH.exists():
            cfg = json.loads(Config.ML_MODEL_CONFIG_PATH.read_text(encoding="utf-8"))
            id2label = cfg.get("id2label", {})
            if id2label:
                ordered = sorted(((int(k), v) for k, v in id2label.items()), key=lambda x: x[0])
                self.labels = [v for _, v in ordered]
        if Config.ML_PREPROCESSOR_PATH.exists():
            pre = json.loads(Config.ML_PREPROCESSOR_PATH.read_text(encoding="utf-8"))
            crop = pre.get("crop_size", {})
            if crop.get("width") and crop.get("height"):
                self.input_size = (int(crop["width"]), int(crop["height"]))
            size = pre.get("size", {})
            if size.get("shortest_edge"):
                self.shortest_edge = int(size["shortest_edge"])
            if pre.get("image_mean"):
                self.mean = np.array(pre["image_mean"], dtype=np.float32)
            if pre.get("image_std"):
                self.std = np.array(pre["image_std"], dtype=np.float32)

    def _load_keras_labels(self):
        if Config.ML_LABELS_PATH.exists():
            data = json.loads(Config.ML_LABELS_PATH.read_text(encoding="utf-8"))
            self.labels = list(data.get("labels", []))
            size = data.get("input_size")
            if isinstance(size, list) and len(size) == 2:
                self.input_size = (int(size[0]), int(size[1]))
            self.preprocessing = data.get("preprocessing", "rescale_0_1")

    def ensure_loaded(self):
        if self._load_attempted:
            return
        self._load_attempted = True

        # 1. Try Keras model first if present & TensorFlow is installed
        keras_candidate = next((p for p in Config.ML_MODEL_PATHS if p.exists()), None)
        if keras_candidate is not None and TF_AVAILABLE:
            try:
                self._load_keras_labels()
                self.keras_model = tf.keras.models.load_model(str(keras_candidate))
                self.model_path = keras_candidate
                self.backend = "keras"
                self.load_error = None
                logger.info("Loaded ANNA Keras model from %s", keras_candidate)
                return
            except Exception as exc:
                logger.exception("Keras model load failed")
                self.load_error = f"Failed to load Keras model {keras_candidate.name}: {exc}"

        # 2. Try ONNX Runtime model (MobileNetV2 PlantVillage 38-class)
        onnx_candidate = next((p for p in Config.ML_ONNX_PATHS if p.exists()), None)
        if onnx_candidate is not None and ORT_AVAILABLE:
            try:
                self._load_onnx_metadata()
                self.ort_session = ort.InferenceSession(
                    str(onnx_candidate),
                    providers=["CPUExecutionProvider"],
                )
                self.ort_input_name = self.ort_session.get_inputs()[0].name
                self.model_path = onnx_candidate
                self.backend = "onnx"
                self.load_error = None
                logger.info("Loaded ANNA ONNX model from %s (%d classes)", onnx_candidate, len(self.labels))
                return
            except Exception as exc:
                logger.exception("ONNX model load failed")
                self.load_error = f"Failed to load ONNX model {onnx_candidate.name}: {exc}"

        # 3. Informative Demo Mode fallback
        if keras_candidate is not None and not TF_AVAILABLE:
            self.load_error = (
                f"Keras model found ({keras_candidate.name}), but TensorFlow is not installed."
            )
        elif onnx_candidate is not None and not ORT_AVAILABLE:
            self.load_error = (
                f"ONNX model found ({onnx_candidate.name}), but onnxruntime is not installed."
            )
        elif not self.load_error:
            self.load_error = (
                "No trained model file found in ml/model/ "
                "(expected anna_model.onnx, anna_model.keras, or anna_model.h5)."
            )

    def status(self) -> dict:
        self.ensure_loaded()
        available = self.backend is not None
        engine_label = (
            "MobileNetV2 PlantVillage (ONNX Runtime)"
            if self.backend == "onnx"
            else "TensorFlow/Keras"
            if self.backend == "keras"
            else "Unavailable"
        )
        return {
            "available": available,
            "backend": self.backend,
            "engine": engine_label,
            "mode": "ml_model" if available else "demo_unavailable",
            "tensorflow_installed": TF_AVAILABLE,
            "onnxruntime_installed": ORT_AVAILABLE,
            "opencv_installed": CV2_AVAILABLE,
            "model_file": self.model_path.name if self.model_path else None,
            "classes_count": len(self.labels),
            "threshold": Config.LOW_CONFIDENCE_THRESHOLD,
            "message": (
                f"Active Model: {engine_label} · {self.model_path.name} ({len(self.labels)} classes)"
                if available
                else (self.load_error or "Model unavailable — running in informative Demo Mode.")
            ),
        }

    def analyze_image_quality(self, image_path: Path) -> dict:
        """
        Computes factual computer-vision diagnostics using OpenCV & Pillow.
        """
        with Image.open(image_path) as pil_img:
            rgb_img = pil_img.convert("RGB")
            width, height = rgb_img.size
            arr = np.asarray(rgb_img)

        brightness = float(arr.mean())
        contrast = float(arr.std())

        metrics = {
            "width": width,
            "height": height,
            "brightness_pct": round(brightness / 255.0 * 100, 1),
            "contrast_score": round(contrast, 1),
            "blur_variance": None,
            "green_coverage_pct": None,
            "chlorotic_yellow_pct": None,
            "necrotic_brown_pct": None,
            "quality_status": "Good",
            "quality_note": "Image resolution and exposure are suitable for scanning.",
            "engine": "OpenCV + Pillow" if CV2_AVAILABLE else "Pillow",
        }

        if CV2_AVAILABLE:
            bgr = cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
            metrics["blur_variance"] = round(lap_var, 1)

            hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
            total_px = float(hsv.shape[0] * hsv.shape[1])

            green_mask = cv2.inRange(hsv, (25, 35, 30), (95, 255, 255))
            yellow_mask = cv2.inRange(hsv, (15, 45, 50), (32, 255, 255))
            brown_mask = cv2.inRange(hsv, (5, 40, 20), (20, 255, 165))

            metrics["green_coverage_pct"] = round(float(np.count_nonzero(green_mask)) / total_px * 100, 1)
            metrics["chlorotic_yellow_pct"] = round(float(np.count_nonzero(yellow_mask)) / total_px * 100, 1)
            metrics["necrotic_brown_pct"] = round(float(np.count_nonzero(brown_mask)) / total_px * 100, 1)

            if lap_var < 55:
                metrics["quality_status"] = "Blurry"
                metrics["quality_note"] = "Photo appears slightly soft or out of focus. Retake closer in bright daylight for sharper leaf detail."
            elif brightness < 55:
                metrics["quality_status"] = "Too Dark"
                metrics["quality_note"] = "Image is underexposed. Move to soft natural light without harsh shadows."
            elif brightness > 220:
                metrics["quality_status"] = "Overexposed"
                metrics["quality_note"] = "Image is very bright. Shield the leaf from direct midday glare."
            elif metrics["green_coverage_pct"] < 8.0 and metrics["chlorotic_yellow_pct"] < 8.0:
                metrics["quality_status"] = "Low Leaf Coverage"
                metrics["quality_note"] = "Very little foliar color detected. Center the leaf so it fills most of the frame."

        return metrics

    def _preprocess_onnx(self, image_path: Path) -> np.ndarray:
        """
        Exact HuggingFace MobileNetV2 preprocessor pipeline:
        1. Resize shortest edge to 256 (bilinear)
        2. Center crop to 224x224
        3. Rescale to [0, 1], normalize with (x - mean) / std
        4. Transpose HWC -> CHW and add batch dimension [1, 3, 224, 224]
        """
        with Image.open(image_path) as img:
            img = img.convert("RGB")
            w, h = img.size
            short = min(w, h)
            scale = self.shortest_edge / float(short)
            new_w, new_h = max(self.input_size[0], int(round(w * scale))), max(self.input_size[1], int(round(h * scale)))
            img = img.resize((new_w, new_h), Image.Resampling.BILINEAR)

            cw, ch = self.input_size
            left = (new_w - cw) // 2
            top = (new_h - ch) // 2
            img = img.crop((left, top, left + cw, top + ch))
            arr = np.asarray(img, dtype=np.float32) / 255.0

        arr = (arr - self.mean) / self.std
        arr = np.transpose(arr, (2, 0, 1))  # CHW
        return np.expand_dims(arr, axis=0).astype(np.float32)

    def _preprocess_keras(self, image_path: Path) -> np.ndarray:
        with Image.open(image_path) as img:
            img = img.convert("RGB").resize(self.input_size, Image.Resampling.BILINEAR)
            arr = np.asarray(img, dtype=np.float32)

        if self.preprocessing == "mobilenet_v2_neg1_1":
            arr = (arr / 127.5) - 1.0
        else:
            arr = arr / 255.0

        return np.expand_dims(arr, axis=0)

    def predict(self, image_path: Path) -> dict:
        self.ensure_loaded()
        metrics = self.analyze_image_quality(image_path)

        if self.backend is None:
            return {
                "prediction_mode": "demo_unavailable",
                "predicted_label": None,
                "confidence": None,
                "top_predictions": [],
                "low_confidence_warning": False,
                "status_message": (
                    "Demo Mode Active — Trained ML model is not currently loaded. "
                    "ANNA verified your image and extracted real OpenCV/Pillow photo diagnostics, "
                    "but did NOT fabricate a disease classification or confidence score."
                ),
                "image_metrics": metrics,
            }

        if self.backend == "onnx":
            tensor = self._preprocess_onnx(image_path)
            raw_out = self.ort_session.run(None, {self.ort_input_name: tensor})[0][0]
            probs = np.asarray(raw_out, dtype=np.float64)
            engine_name = "MobileNetV2 PlantVillage (ONNX)"
        else:
            tensor = self._preprocess_keras(image_path)
            raw_out = self.keras_model.predict(tensor, verbose=0)[0]
            probs = np.asarray(raw_out, dtype=np.float64)
            engine_name = self.model_path.name

        # Softmax if model returned logits
        if probs.min() < 0 or probs.max() > 1.001 or abs(probs.sum() - 1.0) > 0.05:
            exp = np.exp(probs - np.max(probs))
            probs = exp / exp.sum()

        top_indices = np.argsort(probs)[::-1][:3]
        top_predictions = []
        for idx in top_indices:
            label = self.labels[idx] if idx < len(self.labels) else f"Class_{idx}"
            top_predictions.append({"label": label, "confidence": round(float(probs[idx]), 4)})

        best = top_predictions[0]
        low_conf = best["confidence"] < Config.LOW_CONFIDENCE_THRESHOLD

        return {
            "prediction_mode": "ml_model",
            "predicted_label": best["label"],
            "confidence": best["confidence"],
            "top_predictions": top_predictions,
            "low_confidence_warning": low_conf,
            "status_message": (
                f"Low confidence ({best['confidence']*100:.1f}%) from {engine_name}. Please capture a clearer close-up or consult an agricultural expert."
                if low_conf
                else f"Classification completed using {engine_name} ({len(self.labels)} classes)."
            ),
            "image_metrics": metrics,
        }


ml_service = AnnaModelService()
