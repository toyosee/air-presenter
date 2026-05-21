"""
ADVANCED IMAGE PROCESSOR
Optimized for:
- Gesture drawing smoothing
- Presentation rendering
- Annotation enhancement
- Slide preprocessing
- Holographic overlays
- Real-time CV2 pipelines

FEATURES
--------
✅ High-performance resizing
✅ Smart enhancement pipeline
✅ Gesture smoothing
✅ AI-ready preprocessing
✅ Watermark engine
✅ Edge detection
✅ Slide transitions
✅ Annotation rendering
✅ Thumbnail generation
✅ Adaptive sharpening
✅ Color correction
✅ Background cleanup
✅ Compression pipeline
✅ OCR-friendly enhancement
"""

import cv2
import io
import math
import numpy as np

from PIL import (
    Image,
    ImageEnhance,
    ImageFilter
)


class ImageProcessor:

    # =========================================================
    # INIT
    # =========================================================

    def __init__(self):

        self.default_quality = 95

        self.max_dimension = 1920

        self.thumbnail_size = (160, 90)

    # =========================================================
    # RESIZE TO FIT
    # =========================================================

    def resize_to_fit(

        self,
        image,
        max_width=None,
        max_height=None,
        keep_aspect=True

    ):

        if image is None:
            return None

        h, w = image.shape[:2]

        if max_width is None:
            max_width = self.max_dimension

        if max_height is None:
            max_height = self.max_dimension

        if keep_aspect:

            scale = min(
                max_width / w,
                max_height / h
            )

            if scale >= 1:
                return image

            new_w = int(w * scale)
            new_h = int(h * scale)

        else:

            new_w = max_width
            new_h = max_height

        return cv2.resize(

            image,

            (new_w, new_h),

            interpolation=cv2.INTER_AREA
        )

    # =========================================================
    # ENHANCE SLIDE
    # =========================================================

    def enhance_slide(

        self,
        image,
        brightness=1.0,
        contrast=1.1,
        sharpness=1.2,
        denoise=False

    ):

        if image is None:
            return None

        rgb = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        pil = Image.fromarray(rgb)

        # -----------------------------------------------------
        # BRIGHTNESS
        # -----------------------------------------------------

        if brightness != 1.0:

            pil = ImageEnhance.Brightness(
                pil
            ).enhance(brightness)

        # -----------------------------------------------------
        # CONTRAST
        # -----------------------------------------------------

        if contrast != 1.0:

            pil = ImageEnhance.Contrast(
                pil
            ).enhance(contrast)

        # -----------------------------------------------------
        # SHARPNESS
        # -----------------------------------------------------

        if sharpness != 1.0:

            pil = ImageEnhance.Sharpness(
                pil
            ).enhance(sharpness)

        result = np.array(pil)

        result = cv2.cvtColor(
            result,
            cv2.COLOR_RGB2BGR
        )

        # -----------------------------------------------------
        # DENOISE
        # -----------------------------------------------------

        if denoise:

            result = cv2.fastNlMeansDenoisingColored(
                result,
                None,
                5,
                5,
                7,
                21
            )

        return result

    # =========================================================
    # GESTURE SMOOTHING
    # =========================================================

    def smooth_points(

        self,
        points,
        window_size=5

    ):

        if len(points) < 3:
            return points

        smoothed = []

        for i in range(len(points)):

            start = max(0, i - window_size)
            end = min(len(points), i + window_size)

            region = points[start:end]

            avg_x = int(
                np.mean([p[0] for p in region])
            )

            avg_y = int(
                np.mean([p[1] for p in region])
            )

            smoothed.append(
                (avg_x, avg_y)
            )

        return smoothed

    # =========================================================
    # INTERPOLATE POINTS
    # =========================================================

    def interpolate_points(

        self,
        points,
        spacing=5

    ):

        if len(points) < 2:
            return points

        output = []

        for i in range(len(points) - 1):

            p1 = points[i]
            p2 = points[i + 1]

            output.append(p1)

            dist = math.dist(p1, p2)

            if dist > spacing:

                steps = int(dist // spacing)

                for s in range(1, steps):

                    t = s / steps

                    x = int(
                        p1[0] + (p2[0] - p1[0]) * t
                    )

                    y = int(
                        p1[1] + (p2[1] - p1[1]) * t
                    )

                    output.append((x, y))

        output.append(points[-1])

        return output

    # =========================================================
    # WATERMARK
    # =========================================================

    def add_watermark(

        self,
        image,
        text="T.O.Y.O",
        position="bottom-right",
        opacity=0.35

    ):

        overlay = image.copy()

        h, w = image.shape[:2]

        font = cv2.FONT_HERSHEY_SIMPLEX

        scale = 1

        thickness = 2

        text_size = cv2.getTextSize(
            text,
            font,
            scale,
            thickness
        )[0]

        pad = 20

        # -----------------------------------------------------
        # POSITION
        # -----------------------------------------------------

        positions = {

            "bottom-right":
                (
                    w - text_size[0] - pad,
                    h - pad
                ),

            "bottom-left":
                (
                    pad,
                    h - pad
                ),

            "top-right":
                (
                    w - text_size[0] - pad,
                    text_size[1] + pad
                ),

            "top-left":
                (
                    pad,
                    text_size[1] + pad
                ),

            "center":
                (
                    (w - text_size[0]) // 2,
                    h // 2
                )
        }

        x, y = positions.get(
            position,
            positions["bottom-right"]
        )

        cv2.putText(

            overlay,

            text,

            (x, y),

            font,

            scale,

            (255, 255, 255),

            thickness,

            cv2.LINE_AA
        )

        return cv2.addWeighted(

            overlay,
            opacity,

            image,
            1 - opacity,

            0
        )

    # =========================================================
    # TEXT REGION DETECTION
    # =========================================================

    def detect_text_regions(

        self,
        image

    ):

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        binary = cv2.adaptiveThreshold(

            gray,

            255,

            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,

            cv2.THRESH_BINARY_INV,

            11,

            2
        )

        kernel = cv2.getStructuringElement(

            cv2.MORPH_RECT,

            (5, 3)
        )

        dilated = cv2.dilate(
            binary,
            kernel,
            iterations=2
        )

        contours, _ = cv2.findContours(

            dilated,

            cv2.RETR_EXTERNAL,

            cv2.CHAIN_APPROX_SIMPLE
        )

        boxes = []

        for contour in contours:

            x, y, w, h = cv2.boundingRect(
                contour
            )

            area = w * h

            if area > 250:

                boxes.append(
                    (x, y, w, h)
                )

        return boxes

    # =========================================================
    # CREATE THUMBNAIL
    # =========================================================

    def create_thumbnail(

        self,
        image,
        size=None

    ):

        if size is None:
            size = self.thumbnail_size

        thumb = cv2.resize(

            image,

            size,

            interpolation=cv2.INTER_AREA
        )

        return thumb

    # =========================================================
    # COLOR TEMPERATURE
    # =========================================================

    def adjust_color_temperature(

        self,
        image,
        temperature=1.0

    ):

        output = image.copy().astype(np.float32)

        if temperature > 1.0:

            output[:, :, 2] *= temperature

            output[:, :, 1] *= (
                1 + (temperature - 1) * 0.2
            )

        elif temperature < 1.0:

            output[:, :, 0] *= (
                1 + (1 - temperature) * 0.5
            )

        return np.clip(
            output,
            0,
            255
        ).astype(np.uint8)

    # =========================================================
    # REMOVE WHITE BACKGROUND
    # =========================================================

    def remove_background(

        self,
        image,
        threshold=245

    ):

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        _, mask = cv2.threshold(

            gray,

            threshold,

            255,

            cv2.THRESH_BINARY_INV
        )

        result = cv2.bitwise_and(
            image,
            image,
            mask=mask
        )

        return result

    # =========================================================
    # IMAGE COMPRESSION
    # =========================================================

    def compress_image(

        self,
        image,
        quality=85

    ):

        rgb = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2RGB
        )

        pil = Image.fromarray(rgb)

        buffer = io.BytesIO()

        pil.save(

            buffer,

            format="JPEG",

            quality=quality,

            optimize=True
        )

        buffer.seek(0)

        compressed = np.array(
            Image.open(buffer)
        )

        return cv2.cvtColor(

            compressed,

            cv2.COLOR_RGB2BGR
        )

    # =========================================================
    # EDGE DETECTION
    # =========================================================

    def detect_edges(

        self,
        image,
        low_threshold=50,
        high_threshold=150

    ):

        gray = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2GRAY
        )

        return cv2.Canny(
            gray,
            low_threshold,
            high_threshold
        )

    # =========================================================
    # SLIDE TRANSITION
    # =========================================================

    def blend_slides(

        self,
        slide1,
        slide2,
        progress=0.5

    ):

        h = max(
            slide1.shape[0],
            slide2.shape[0]
        )

        w = max(
            slide1.shape[1],
            slide2.shape[1]
        )

        s1 = cv2.resize(slide1, (w, h))

        s2 = cv2.resize(slide2, (w, h))

        return cv2.addWeighted(

            s1,
            1 - progress,

            s2,
            progress,

            0
        )

    # =========================================================
    # AUTO ROTATE
    # =========================================================

    def auto_rotate(

        self,
        image

    ):

        h, w = image.shape[:2]

        # Most slides should be landscape
        if h > w:

            return cv2.rotate(

                image,

                cv2.ROTATE_90_CLOCKWISE
            )

        return image

    # =========================================================
    # TEXT SHARPENING
    # =========================================================

    def enhance_text_clarity(

        self,
        image,
        strength=1.5

    ):

        blurred = cv2.GaussianBlur(

            image,

            (0, 0),

            3
        )

        sharpened = cv2.addWeighted(

            image,
            1 + strength,

            blurred,
            -strength,

            0
        )

        return np.clip(

            sharpened,

            0,

            255

        ).astype(np.uint8)

    # =========================================================
    # HOLOGRAPHIC GLOW
    # =========================================================

    def add_holographic_glow(

        self,
        image,
        intensity=0.15

    ):

        glow = cv2.GaussianBlur(

            image,

            (0, 0),

            15
        )

        return cv2.addWeighted(

            image,
            1.0,

            glow,
            intensity,

            0
        )

    # =========================================================
    # DRAW TRAIL
    # =========================================================

    def draw_motion_trail(

        self,
        frame,
        points,
        color=(0, 255, 255)

    ):

        if len(points) < 2:
            return frame

        for i in range(1, len(points)):

            alpha = i / len(points)

            thickness = max(
                1,
                int(alpha * 8)
            )

            cv2.line(

                frame,

                points[i - 1],

                points[i],

                color,

                thickness,

                cv2.LINE_AA
            )

        return frame

    # =========================================================
    # NORMALIZE IMAGE
    # =========================================================

    def normalize_image(self, image):

        return cv2.normalize(

            image,

            None,

            0,

            255,

            cv2.NORM_MINMAX
        )

    # =========================================================
    # FAST PREPROCESS
    # =========================================================

    def fast_preprocess(self, image):

        image = self.resize_to_fit(
            image
        )

        image = self.enhance_text_clarity(
            image,
            strength=1.0
        )

        image = self.adjust_color_temperature(
            image,
            1.05
        )

        return image