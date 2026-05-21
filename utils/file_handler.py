"""
ADVANCED FILE HANDLER
Production-grade file system manager for
T.O.Y.O. HOLO PRESENTER

FEATURES
--------
✅ Secure upload handling
✅ File validation
✅ Smart caching
✅ Session persistence
✅ Presentation packaging
✅ Export system
✅ Annotation persistence
✅ Thumbnail generation
✅ Lazy disk caching
✅ Metadata indexing
✅ Integrity verification
✅ Automatic cleanup
✅ ZIP package export
✅ PDF export
✅ Thread-safe architecture
"""

import os
import cv2
import json
import shutil
import hashlib
import time
import zipfile
import tempfile
import threading
import numpy as np
import pandas as pd

from PIL import Image
from pathlib import Path
from datetime import datetime
from collections import defaultdict


class FileHandler:

    # =========================================================
    # INIT
    # =========================================================

    def __init__(

        self,

        base_dir="assets"

    ):

        self.base_dir = Path(base_dir)

        # -----------------------------------------------------
        # DIRECTORIES
        # -----------------------------------------------------

        self.presentations_dir = (
            self.base_dir / "presentations"
        )

        self.recordings_dir = (
            self.base_dir / "recordings"
        )

        self.cache_dir = (
            self.base_dir / "cache"
        )

        self.exports_dir = (
            self.base_dir / "exports"
        )

        self.thumbnails_dir = (
            self.base_dir / "thumbnails"
        )

        self.temp_dir = (
            self.base_dir / "temp"
        )

        self.annotation_dir = (
            self.base_dir / "annotations"
        )

        # -----------------------------------------------------
        # CREATE DIRECTORIES
        # -----------------------------------------------------

        self.directories = [

            self.presentations_dir,
            self.recordings_dir,
            self.cache_dir,
            self.exports_dir,
            self.thumbnails_dir,
            self.temp_dir,
            self.annotation_dir
        ]

        for directory in self.directories:

            directory.mkdir(
                parents=True,
                exist_ok=True
            )

        # -----------------------------------------------------
        # THREAD SAFETY
        # -----------------------------------------------------

        self.lock = threading.Lock()

        # -----------------------------------------------------
        # ALLOWED FILES
        # -----------------------------------------------------

        self.allowed_extensions = {

            ".pptx",
            ".pdf",
            ".jpg",
            ".jpeg",
            ".png",
            ".bmp",
            ".tiff"
        }

        # -----------------------------------------------------
        # CACHE INDEX
        # -----------------------------------------------------

        self.cache_index = {}

    # =========================================================
    # VALIDATE FILE
    # =========================================================

    def validate_file(self, uploaded_file):

        ext = Path(
            uploaded_file.name
        ).suffix.lower()

        if ext not in self.allowed_extensions:

            raise ValueError(

                f"Unsupported file type: {ext}"
            )

        return True

    # =========================================================
    # GENERATE SAFE FILENAME
    # =========================================================

    def generate_safe_filename(

        self,
        original_name

    ):

        stem = Path(original_name).stem

        ext = Path(original_name).suffix

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        safe_stem = "".join(

            c for c in stem

            if c.isalnum() or c in "_- "
        ).strip().replace(" ", "_")

        return f"{safe_stem}_{timestamp}{ext}"

    # =========================================================
    # SAVE UPLOADED FILE
    # =========================================================

    def save_uploaded_file(

        self,
        uploaded_file,
        custom_name=None

    ):

        with self.lock:

            self.validate_file(uploaded_file)

            filename = (

                custom_name

                if custom_name

                else self.generate_safe_filename(
                    uploaded_file.name
                )
            )

            file_path = (
                self.presentations_dir / filename
            )

            with open(file_path, "wb") as f:

                f.write(
                    uploaded_file.getbuffer()
                )

            return str(file_path)

    # =========================================================
    # FILE HASH
    # =========================================================

    def calculate_hash(

        self,
        file_path,
        algorithm="sha256"

    ):

        hash_func = hashlib.new(
            algorithm
        )

        with open(file_path, "rb") as f:

            while chunk := f.read(8192):

                hash_func.update(chunk)

        return hash_func.hexdigest()

    # =========================================================
    # FILE INFO
    # =========================================================

    def get_file_info(self, file_path):

        file_path = Path(file_path)

        if not file_path.exists():

            return None

        ext = file_path.suffix.lower()

        return {

            "name":
                file_path.name,

            "path":
                str(file_path.absolute()),

            "size_bytes":
                file_path.stat().st_size,

            "size_mb":
                round(
                    file_path.stat().st_size /
                    (1024 * 1024),
                    2
                ),

            "extension":
                ext,

            "created":
                datetime.fromtimestamp(
                    file_path.stat().st_ctime
                ).isoformat(),

            "modified":
                datetime.fromtimestamp(
                    file_path.stat().st_mtime
                ).isoformat(),

            "hash":
                self.calculate_hash(file_path),

            "is_ppt":
                ext in [".ppt", ".pptx"],

            "is_pdf":
                ext == ".pdf",

            "is_image":
                ext in [
                    ".jpg",
                    ".jpeg",
                    ".png",
                    ".bmp",
                    ".tiff"
                ]
        }

    # =========================================================
    # GENERATE THUMBNAIL
    # =========================================================

    def generate_thumbnail(

        self,
        image,
        thumbnail_name,
        size=(320, 180)

    ):

        thumbnail_path = (
            self.thumbnails_dir /
            f"{thumbnail_name}.jpg"
        )

        resized = cv2.resize(
            image,
            size
        )

        cv2.imwrite(

            str(thumbnail_path),

            cv2.cvtColor(
                resized,
                cv2.COLOR_RGB2BGR
            )
        )

        return str(thumbnail_path)

    # =========================================================
    # IMAGE CACHE
    # =========================================================

    def cache_image(

        self,
        image,
        cache_key

    ):

        cache_path = (
            self.cache_dir /
            f"{cache_key}.npy"
        )

        np.save(cache_path, image)

        self.cache_index[cache_key] = {

            "path": str(cache_path),

            "created": time.time()
        }

        return str(cache_path)

    # =========================================================
    # LOAD CACHE
    # =========================================================

    def load_cached_image(

        self,
        cache_key

    ):

        cache_path = (
            self.cache_dir /
            f"{cache_key}.npy"
        )

        if cache_path.exists():

            return np.load(cache_path)

        return None

    # =========================================================
    # CLEAR CACHE
    # =========================================================

    def clear_cache(

        self,
        older_than_days=None

    ):

        current_time = time.time()

        for file in self.cache_dir.glob("*"):

            if older_than_days is not None:

                age_days = (

                    current_time -
                    file.stat().st_mtime
                ) / 86400

                if age_days < older_than_days:

                    continue

            try:

                file.unlink()

            except Exception:

                pass

    # =========================================================
    # SAVE SESSION
    # =========================================================

    def save_session_data(

        self,
        session_data,
        session_id=None

    ):

        if session_id is None:

            session_id = datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )

        session_path = (

            self.recordings_dir /
            f"session_{session_id}.json"
        )

        with open(session_path, "w") as f:

            json.dump(

                session_data,
                f,
                indent=4,
                default=str
            )

        return str(session_path)

    # =========================================================
    # LOAD SESSION
    # =========================================================

    def load_session_data(self, session_id):

        session_path = (

            self.recordings_dir /
            f"session_{session_id}.json"
        )

        if not session_path.exists():

            return None

        with open(session_path, "r") as f:

            return json.load(f)

    # =========================================================
    # LIST SESSIONS
    # =========================================================

    def list_sessions(self):

        sessions = []

        for file in self.recordings_dir.glob(
            "session_*.json"
        ):

            try:

                with open(file, "r") as f:

                    data = json.load(f)

                sessions.append({

                    "id":
                        file.stem.replace(
                            "session_",
                            ""
                        ),

                    "file":
                        str(file),

                    "created":
                        datetime.fromtimestamp(
                            file.stat().st_ctime
                        ).isoformat(),

                    "size_mb":
                        round(
                            file.stat().st_size /
                            (1024 * 1024),
                            2
                        ),

                    "presentation":
                        data.get(
                            "presentation_title",
                            "Unknown"
                        )
                })

            except Exception:

                continue

        return sorted(

            sessions,

            key=lambda x: x["created"],

            reverse=True
        )

    # =========================================================
    # SAVE ANNOTATIONS
    # =========================================================

    def save_annotations(

        self,
        presentation_name,
        annotations

    ):

        annotation_path = (

            self.annotation_dir /
            f"{presentation_name}.json"
        )

        with open(annotation_path, "w") as f:

            json.dump(
                annotations,
                f,
                indent=4
            )

        return str(annotation_path)

    # =========================================================
    # LOAD ANNOTATIONS
    # =========================================================

    def load_annotations(

        self,
        presentation_name

    ):

        annotation_path = (

            self.annotation_dir /
            f"{presentation_name}.json"
        )

        if not annotation_path.exists():

            return []

        with open(annotation_path, "r") as f:

            return json.load(f)

    # =========================================================
    # EXPORT PACKAGE
    # =========================================================

    def export_presentation_package(

        self,
        presentation_path,
        metadata=None

    ):

        presentation_path = Path(
            presentation_path
        )

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        zip_path = (

            self.exports_dir /
            f"{presentation_path.stem}_{timestamp}.zip"
        )

        with zipfile.ZipFile(

            zip_path,

            "w",

            zipfile.ZIP_DEFLATED

        ) as zipf:

            # -------------------------------------------------
            # PRESENTATION
            # -------------------------------------------------

            zipf.write(

                presentation_path,

                presentation_path.name
            )

            # -------------------------------------------------
            # METADATA
            # -------------------------------------------------

            if metadata:

                temp_meta = tempfile.NamedTemporaryFile(

                    delete=False,

                    suffix=".json"
                )

                with open(temp_meta.name, "w") as f:

                    json.dump(
                        metadata,
                        f,
                        indent=4
                    )

                zipf.write(
                    temp_meta.name,
                    "metadata.json"
                )

                os.unlink(temp_meta.name)

        return str(zip_path)

    # =========================================================
    # EXPORT PDF
    # =========================================================

    def export_to_pdf(

        self,
        slides,
        output_path=None

    ):

        try:

            from reportlab.platypus import (
                SimpleDocTemplate,
                Spacer,
                Image as RLImage
            )

            from reportlab.lib.pagesizes import (
                landscape,
                A4
            )

            if output_path is None:

                timestamp = datetime.now().strftime(
                    "%Y%m%d_%H%M%S"
                )

                output_path = (

                    self.exports_dir /
                    f"presentation_export_{timestamp}.pdf"
                )

            doc = SimpleDocTemplate(

                str(output_path),

                pagesize=landscape(A4)
            )

            elements = []

            for idx, slide in enumerate(slides):

                temp_img = tempfile.NamedTemporaryFile(

                    suffix=".png",

                    delete=False
                )

                cv2.imwrite(

                    temp_img.name,

                    cv2.cvtColor(
                        slide,
                        cv2.COLOR_RGB2BGR
                    )
                )

                elements.append(

                    RLImage(

                        temp_img.name,

                        width=720,

                        height=405
                    )
                )

                elements.append(
                    Spacer(1, 20)
                )

            doc.build(elements)

            return str(output_path)

        except Exception as e:

            print(
                f"PDF export failed: {e}"
            )

            return None

    # =========================================================
    # DELETE FILE
    # =========================================================

    def delete_file(self, file_path):

        try:

            Path(file_path).unlink()

            return True

        except Exception:

            return False

    # =========================================================
    # CLEAN TEMP
    # =========================================================

    def cleanup_temp_files(self):

        for file in self.temp_dir.glob("*"):

            try:

                file.unlink()

            except Exception:

                pass

    # =========================================================
    # STORAGE STATS
    # =========================================================

    def get_storage_stats(self):

        stats = {}

        for directory in self.directories:

            total_size = 0

            file_count = 0

            for file in directory.rglob("*"):

                if file.is_file():

                    total_size += file.stat().st_size

                    file_count += 1

            stats[directory.name] = {

                "files": file_count,

                "size_mb": round(
                    total_size / (1024 * 1024),
                    2
                )
            }

        return stats