"""
ADVANCED PRESENTATION ENGINE
Production-grade presentation rendering engine for
T.O.Y.O. HOLO PRESENTER

FEATURES
--------
✅ Proper separation of concerns
✅ Lazy slide loading
✅ Smart slide caching
✅ Viewport transform system
✅ Aspect-ratio preservation
✅ High-performance rendering
✅ PDF rendering
✅ PPTX conversion support
✅ Image presentation support
✅ Transition-ready architecture
✅ Zoom & pan engine
✅ Memory optimization
✅ Thread-safe rendering prep
"""

import cv2
import numpy as np
import fitz
import tempfile
import subprocess
import shutil
import os
import threading

from pathlib import Path
from PIL import Image


class PresentationEngine:

    # =========================================================
    # INIT
    # =========================================================

    def __init__(self):

        # -----------------------------------------------------
        # PRESENTATION DATA
        # -----------------------------------------------------

        self.slide_sources = []

        self.current_slide_index = 0

        self.total_slides = 0

        # -----------------------------------------------------
        # VIEWPORT
        # -----------------------------------------------------

        self.zoom_level = 1.0

        self.camera_x = 0.5
        self.camera_y = 0.5

        # -----------------------------------------------------
        # CACHE
        # -----------------------------------------------------

        self.slide_cache = {}

        self.max_cache_size = 3

        self.cached_render = None

        self.cached_render_state = None

        # -----------------------------------------------------
        # METADATA
        # -----------------------------------------------------

        self.slide_metadata = []

        # -----------------------------------------------------
        # THREAD SAFETY
        # -----------------------------------------------------

        self.render_lock = threading.Lock()

        # -----------------------------------------------------
        # TRANSITIONS
        # -----------------------------------------------------

        self.transition_type = "fade"

    # =========================================================
    # LOAD PRESENTATION
    # =========================================================

    def load_presentation(self, file_path):

        file_ext = Path(file_path).suffix.lower()

        self.clear()

        if file_ext == ".pdf":

            self.load_pdf(file_path)

        elif file_ext == ".pptx":

            self.load_pptx(file_path)

        elif file_ext in [

            ".jpg",
            ".jpeg",
            ".png",
            ".bmp",
            ".tiff"

        ]:

            self.load_single_image(file_path)

        else:

            raise ValueError(
                f"Unsupported format: {file_ext}"
            )

        self.total_slides = len(self.slide_sources)

        return self.total_slides

    # =========================================================
    # CLEAR ENGINE
    # =========================================================

    def clear(self):

        self.slide_sources.clear()

        self.slide_cache.clear()

        self.slide_metadata.clear()

        self.cached_render = None

        self.cached_render_state = None

        self.current_slide_index = 0

    # =========================================================
    # PDF LOADING
    # =========================================================

    def load_pdf(self, file_path):

        doc = fitz.open(file_path)

        for page_index in range(len(doc)):

            self.slide_sources.append({

                "type": "pdf",

                "path": file_path,

                "page": page_index
            })

            self.slide_metadata.append({

                "title": f"Slide {page_index + 1}",

                "notes": "",

                "transition": "fade"
            })

        doc.close()

    # =========================================================
    # PPTX LOADING
    # =========================================================

    def load_pptx(self, file_path):

        temp_dir = tempfile.mkdtemp()

        try:

            # -------------------------------------------------
            # CONVERT PPTX TO PDF USING LIBREOFFICE
            # -------------------------------------------------

            subprocess.run([

                "soffice",
                "--headless",
                "--convert-to",
                "pdf",
                file_path,
                "--outdir",
                temp_dir

            ], check=True)

            pdf_file = next(
                Path(temp_dir).glob("*.pdf")
            )

            self.load_pdf(str(pdf_file))

        except Exception as e:

            raise RuntimeError(
                f"PPTX conversion failed: {e}"
            )

    # =========================================================
    # SINGLE IMAGE
    # =========================================================

    def load_single_image(self, file_path):

        self.slide_sources.append({

            "type": "image",

            "path": file_path
        })

        self.slide_metadata.append({

            "title": Path(file_path).stem,

            "notes": "",

            "transition": "fade"
        })

    # =========================================================
    # CACHE MANAGEMENT
    # =========================================================

    def maintain_cache(self):

        valid_indexes = {

            self.current_slide_index - 1,
            self.current_slide_index,
            self.current_slide_index + 1
        }

        keys_to_remove = [

            key for key in self.slide_cache

            if key not in valid_indexes
        ]

        for key in keys_to_remove:

            del self.slide_cache[key]

    # =========================================================
    # LOAD SLIDE
    # =========================================================

    def load_slide(self, slide_index):

        if slide_index in self.slide_cache:

            return self.slide_cache[slide_index]

        source = self.slide_sources[slide_index]

        slide = None

        # -----------------------------------------------------
        # PDF
        # -----------------------------------------------------

        if source["type"] == "pdf":

            doc = fitz.open(source["path"])

            page = doc[source["page"]]

            pix = page.get_pixmap(

                matrix=fitz.Matrix(2, 2),

                alpha=False
            )

            img = Image.frombytes(

                "RGB",
                [pix.width, pix.height],
                pix.samples
            )

            slide = np.array(img)

            doc.close()

        # -----------------------------------------------------
        # IMAGE
        # -----------------------------------------------------

        elif source["type"] == "image":

            img = cv2.imread(source["path"])

            slide = cv2.cvtColor(
                img,
                cv2.COLOR_BGR2RGB
            )

        # -----------------------------------------------------
        # CACHE
        # -----------------------------------------------------

        self.slide_cache[slide_index] = slide

        self.maintain_cache()

        return slide

    # =========================================================
    # SLIDE NAVIGATION
    # =========================================================

    def next_slide(self):

        if self.current_slide_index < self.total_slides - 1:

            self.current_slide_index += 1

            self.invalidate_render_cache()

            return True

        return False

    def previous_slide(self):

        if self.current_slide_index > 0:

            self.current_slide_index -= 1

            self.invalidate_render_cache()

            return True

        return False

    def go_to_slide(self, index):

        if 0 <= index < self.total_slides:

            self.current_slide_index = index

            self.invalidate_render_cache()

            return True

        return False

    # =========================================================
    # VIEWPORT CONTROL
    # =========================================================

    def zoom_in(self):

        self.zoom_level = min(
            3.0,
            self.zoom_level + 0.1
        )

        self.invalidate_render_cache()

    def zoom_out(self):

        self.zoom_level = max(
            0.5,
            self.zoom_level - 0.1
        )

        self.invalidate_render_cache()

    def set_zoom(self, value):

        self.zoom_level = max(
            0.5,
            min(value, 3.0)
        )

        self.invalidate_render_cache()

    def move_camera(self, dx, dy):

        self.camera_x += dx

        self.camera_y += dy

        self.camera_x = max(
            0.0,
            min(self.camera_x, 1.0)
        )

        self.camera_y = max(
            0.0,
            min(self.camera_y, 1.0)
        )

        self.invalidate_render_cache()

    def reset_view(self):

        self.zoom_level = 1.0

        self.camera_x = 0.5

        self.camera_y = 0.5

        self.invalidate_render_cache()

    # =========================================================
    # RENDER CACHE
    # =========================================================

    def invalidate_render_cache(self):

        self.cached_render = None

        self.cached_render_state = None

    # =========================================================
    # VIEWPORT RENDERING
    # =========================================================

    def render_viewport(

        self,
        slide,
        output_size=(1280, 720)

    ):

        out_w, out_h = output_size

        h, w = slide.shape[:2]

        # -----------------------------------------------------
        # APPLY ZOOM
        # -----------------------------------------------------

        zoomed_w = int(w / self.zoom_level)

        zoomed_h = int(h / self.zoom_level)

        # -----------------------------------------------------
        # CAMERA CENTER
        # -----------------------------------------------------

        center_x = int(w * self.camera_x)

        center_y = int(h * self.camera_y)

        x1 = center_x - zoomed_w // 2
        y1 = center_y - zoomed_h // 2

        x2 = x1 + zoomed_w
        y2 = y1 + zoomed_h

        # -----------------------------------------------------
        # CLAMP
        # -----------------------------------------------------

        x1 = max(0, x1)
        y1 = max(0, y1)

        x2 = min(w, x2)
        y2 = min(h, y2)

        cropped = slide[y1:y2, x1:x2]

        # -----------------------------------------------------
        # ASPECT-RATIO FIT
        # -----------------------------------------------------

        crop_h, crop_w = cropped.shape[:2]

        scale = min(
            out_w / crop_w,
            out_h / crop_h
        )

        new_w = int(crop_w * scale)
        new_h = int(crop_h * scale)

        resized = cv2.resize(

            cropped,

            (new_w, new_h),

            interpolation=cv2.INTER_LINEAR
        )

        # -----------------------------------------------------
        # LETTERBOX
        # -----------------------------------------------------

        canvas = np.zeros(

            (out_h, out_w, 3),

            dtype=np.uint8
        )

        offset_x = (out_w - new_w) // 2
        offset_y = (out_h - new_h) // 2

        canvas[
            offset_y:offset_y + new_h,
            offset_x:offset_x + new_w
        ] = resized

        return canvas

    # =========================================================
    # GET CURRENT SLIDE
    # =========================================================

    def get_current_slide(

        self,
        output_size=(1280, 720)

    ):

        with self.render_lock:

            render_state = (

                self.current_slide_index,
                self.zoom_level,
                self.camera_x,
                self.camera_y,
                output_size
            )

            # -------------------------------------------------
            # USE CACHE
            # -------------------------------------------------

            if (

                self.cached_render is not None and
                self.cached_render_state == render_state

            ):

                return self.cached_render.copy()

            # -------------------------------------------------
            # LOAD SLIDE
            # -------------------------------------------------

            slide = self.load_slide(
                self.current_slide_index
            )

            rendered = self.render_viewport(

                slide,
                output_size
            )

            # -------------------------------------------------
            # CACHE
            # -------------------------------------------------

            self.cached_render = rendered

            self.cached_render_state = render_state

            return rendered.copy()

    # =========================================================
    # SLIDE INFO
    # =========================================================

    def get_slide_info(self):

        if not self.slide_metadata:

            return {}

        meta = self.slide_metadata[
            self.current_slide_index
        ]

        return {

            "current":
                self.current_slide_index + 1,

            "total":
                self.total_slides,

            "title":
                meta["title"],

            "notes":
                meta["notes"],

            "progress":
                (
                    (self.current_slide_index + 1)
                    / self.total_slides
                ) * 100
        }

    # =========================================================
    # TRANSITION PLACEHOLDER
    # =========================================================

    def apply_transition(

        self,
        previous_frame,
        current_frame,
        alpha

    ):

        if self.transition_type == "fade":

            return cv2.addWeighted(

                previous_frame,
                1 - alpha,

                current_frame,
                alpha,

                0
            )

        return current_frame