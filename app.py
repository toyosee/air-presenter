"""
T.O.Y.O. HOLO PRESENTER
PRODUCTION-STABLE VERSION
FIXED GESTURE COORDINATION + SAFE CAMERA HANDLING
"""

import cv2
import streamlit as st
import time
import numpy as np
from pathlib import Path
import tempfile
import traceback

from modules.gesture_controller import GestureController
from modules.presentation_engine import PresentationEngine
from modules.ar_overlay import AROverlay
from modules.analytics_tracker import AnalyticsTracker

# =========================================================
# STREAMLIT CONFIG
# =========================================================

st.set_page_config(
    layout="wide",
    page_title="Holo Presenter",
    page_icon="🎯"
)


# =========================================================
# MAIN APPLICATION
# =========================================================

class HoloPresenter:

    # =====================================================
    # INIT
    # =====================================================

    def __init__(self):

        # -------------------------------------------------
        # CORE MODULES
        # -------------------------------------------------

        try:
            self.gesture_controller = GestureController(
                model_path="hand_landmarker.task"
            )

        except Exception as e:

            st.error(f"❌ Gesture Engine Failed: {e}")
            raise

        self.presentation_engine = PresentationEngine()
        self.ar_overlay = AROverlay()
        self.analytics = AnalyticsTracker()

        # -------------------------------------------------
        # STATE
        # -------------------------------------------------

        self.current_gesture = "STANDBY"

        self.camera = None

        self.session_start = time.time()

        # -------------------------------------------------
        # SLIDE NAVIGATION
        # -------------------------------------------------

        self.last_slide_change = 0
        self.slide_debounce = 0.8

        # -------------------------------------------------
        # STATUS
        # -------------------------------------------------

        self.status_message = ""
        self.status_time = 0

        # -------------------------------------------------
        # DRAWING
        # -------------------------------------------------

        self.current_line_start = None
        self.highlight_start = None

        # -------------------------------------------------
        # POINTER SMOOTHING
        # -------------------------------------------------

        self.prev_x = None
        self.prev_y = None

        self.smooth_factor = 0.75

        self.calibration_x = 0
        self.calibration_y = 0

        self.interaction_margin = 60

        self.deadzone = 3

    # =====================================================
    # STATUS
    # =====================================================

    def show_status(self, message, duration=1.5):

        self.status_message = message
        self.status_time = time.time()

    # =====================================================
    # LOAD PRESENTATION
    # =====================================================

    def load_presentation(self, uploaded_file):

        if uploaded_file is None:
            return 0

        try:

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=Path(uploaded_file.name).suffix
            ) as tmp:

                tmp.write(uploaded_file.getvalue())

                tmp_path = tmp.name

            num_slides = self.presentation_engine.load_presentation(
                tmp_path
            )

            Path(tmp_path).unlink(missing_ok=True)

            return num_slides

        except Exception as e:

            st.error(f"❌ Failed to load presentation: {e}")

            traceback.print_exc()

            return 0

    # =====================================================
    # COORDINATE MAPPING
    # =====================================================

    def map_gesture_to_display(
        self,
        normalized_coords,
        display
    ):

        if normalized_coords is None:
            return None

        nx, ny = normalized_coords

        # -------------------------------------------------
        # MIRROR CORRECTION
        # -------------------------------------------------

        nx = 1.0 - nx

        display_h, display_w = display.shape[:2]

        # -------------------------------------------------
        # INTERACTION AREA
        # -------------------------------------------------

        margin = self.interaction_margin

        raw_x = np.interp(
            nx,
            (0, 1),
            (margin, display_w - margin)
        )

        raw_y = np.interp(
            ny,
            (0, 1),
            (margin, display_h - margin)
        )

        raw_x = int(raw_x)
        raw_y = int(raw_y)

        # -------------------------------------------------
        # CALIBRATION
        # -------------------------------------------------

        raw_x += self.calibration_x
        raw_y += self.calibration_y

        # -------------------------------------------------
        # INITIALIZE
        # -------------------------------------------------

        if self.prev_x is None:

            self.prev_x = raw_x
            self.prev_y = raw_y

        # -------------------------------------------------
        # DEADZONE
        # -------------------------------------------------

        if abs(raw_x - self.prev_x) < self.deadzone:
            raw_x = self.prev_x

        if abs(raw_y - self.prev_y) < self.deadzone:
            raw_y = self.prev_y

        # -------------------------------------------------
        # SMOOTHING
        # -------------------------------------------------

        x = int(
            self.prev_x * self.smooth_factor +
            raw_x * (1 - self.smooth_factor)
        )

        y = int(
            self.prev_y * self.smooth_factor +
            raw_y * (1 - self.smooth_factor)
        )

        self.prev_x = x
        self.prev_y = y

        return x, y

    # =====================================================
    # SLIDE RENDERER
    # =====================================================

    def render_slide(self, slide, frame_shape):

        frame_h, frame_w = frame_shape[:2]

        if slide is None or slide.size == 0:

            blank = np.zeros(
                (frame_h, frame_w, 3),
                dtype=np.uint8
            )

            cv2.putText(
                blank,
                "No Presentation Loaded",
                (50, frame_h // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (180, 180, 180),
                2
            )

            return blank

        slide_h, slide_w = slide.shape[:2]

        scale = min(
            frame_w / slide_w,
            frame_h / slide_h
        )

        new_w = int(slide_w * scale)
        new_h = int(slide_h * scale)

        resized = cv2.resize(
            slide,
            (new_w, new_h)
        )

        canvas = np.zeros(
            (frame_h, frame_w, 3),
            dtype=np.uint8
        )

        x_offset = (frame_w - new_w) // 2
        y_offset = (frame_h - new_h) // 2

        canvas[
            y_offset:y_offset + new_h,
            x_offset:x_offset + new_w
        ] = resized

        return canvas

    # =====================================================
    # GESTURE ICON
    # =====================================================

    def get_gesture_icon(self, gesture):

        icons = {

            "LASER": "🔴",

            "DRAW": "✏️",

            "HIGHLIGHT": "🟡",

            "NEXT": "➡️",

            "PREV": "⬅️",

            "RESET": "🗑️",

            "STANDBY": "💤",

            "PINCH": "🔍"
        }

        return icons.get(gesture, "🎯")

    # =====================================================
    # CAMERA INIT
    # =====================================================

    def initialize_camera(self):

        self.camera = cv2.VideoCapture(
            0,
            cv2.CAP_DSHOW
        )

        self.camera.set(
            cv2.CAP_PROP_FRAME_WIDTH,
            1280
        )

        self.camera.set(
            cv2.CAP_PROP_FRAME_HEIGHT,
            720
        )

        if not self.camera.isOpened():

            st.error("❌ Unable to access webcam.")

            return False

        return True

    # =====================================================
    # MAIN LOOP
    # =====================================================

    def run(self):

        # -------------------------------------------------
        # HEADER
        # -------------------------------------------------

        st.markdown(
            """
            <h1 style='text-align:center; color:#00ff88;'>
            🎯 T.O.Y.O. HOLO PRESENTER
            </h1>
            """,
            unsafe_allow_html=True
        )

        # -------------------------------------------------
        # LAYOUT
        # -------------------------------------------------

        col_video, col_controls = st.columns([3, 1])

        with col_video:

            frame_placeholder = st.empty()

        with col_controls:

            uploaded = st.file_uploader(
                "📁 Upload Presentation",
                type=['pptx', 'pdf', 'jpg', 'png']
            )

            if uploaded:

                num = self.load_presentation(uploaded)

                if num > 0:

                    self.show_status(
                        f"Loaded {num} slides"
                    )

                    st.success(
                        f"Loaded {num} slides"
                    )

            info = self.presentation_engine.get_slide_info()

            if info and info.get('total', 0) > 0:

                st.metric(
                    "Slide",
                    f"{info['current']} / {info['total']}"
                )

                st.progress(
                    info['progress'] / 100
                )

                st.caption(
                    info['title'][:50]
                )

            st.markdown("---", unsafe_allow_html=True)

            st.markdown("### 🖐️ Current Mode", unsafe_allow_html=True)

            mode_box = st.empty()

            st.markdown("---", unsafe_allow_html=True)

            fps_metric = st.metric(
                "FPS",
                "0"
            )

        # -------------------------------------------------
        # SIDEBAR
        # -------------------------------------------------

        with st.sidebar:

            st.markdown("## 🎮 Gesture Guide")

            st.markdown("""
            | Gesture | Action |
            |---------|--------|
            | ☝️ Index | Laser |
            | ✌️ Index + Middle | Draw |
            | 👍 Thumb + Index | Highlight |
            | 🖐️ Open Palm | Next Slide |
            | 👍 Thumb Only | Previous |
            | ✊ Fist | Standby |
            """, unsafe_allow_html=True)

            if st.button("🗑️ Clear Drawings"):

                self.ar_overlay.clear_all_annotations()

                self.show_status(
                    "Annotations cleared"
                )

        # -------------------------------------------------
        # CAMERA
        # -------------------------------------------------

        if not self.initialize_camera():
            return

        status_container = st.empty()

        # -------------------------------------------------
        # MAIN LOOP
        # -------------------------------------------------

        try:

            while self.camera.isOpened():

                success, frame = self.camera.read()

                if not success or frame is None:

                    time.sleep(0.05)

                    continue

                # -----------------------------------------
                # MIRROR CAMERA
                # -----------------------------------------

                frame = cv2.flip(frame, 1)

                # -----------------------------------------
                # GESTURES
                # -----------------------------------------

                gesture_data = self.gesture_controller.process_frame(
                    frame
                )

                # -----------------------------------------
                # VISUALIZATION
                # -----------------------------------------

                if gesture_data.get("detected", False):

                    frame = self.gesture_controller.draw_hand_visualization(
                        frame,
                        gesture_data
                    )

                # -----------------------------------------
                # LOAD SLIDE
                # -----------------------------------------

                try:

                    slide = self.presentation_engine.get_current_slide()

                except Exception:

                    slide = np.zeros(
                        (720, 1280, 3),
                        dtype=np.uint8
                    )

                display = self.render_slide(
                    slide,
                    frame.shape
                )

                current_time = time.time()

                # -----------------------------------------
                # PROCESS GESTURES
                # -----------------------------------------

                for gesture in gesture_data.get("gestures", []):

                    g_name = gesture[0]

                    # =====================================
                    # LASER
                    # =====================================

                    if g_name == "LASER" and gesture[2]:

                        coords = self.map_gesture_to_display(
                            gesture[2],
                            display
                        )

                        if coords:

                            x, y = coords

                            display = self.ar_overlay.draw_laser(
                                display,
                                x,
                                y
                            )

                            self.current_gesture = "LASER"

                    # =====================================
                    # DRAW
                    # =====================================

                    elif g_name == "DRAW" and gesture[2]:

                        coords = self.map_gesture_to_display(
                            gesture[2],
                            display
                        )

                        if coords:

                            x, y = coords

                            if self.current_line_start:

                                display = self.ar_overlay.draw_line_on_slide(
                                    display,
                                    self.current_line_start,
                                    (x, y)
                                )

                                self.ar_overlay.add_drawing_line(
                                    self.current_line_start,
                                    (x, y)
                                )

                            self.current_line_start = (x, y)

                            self.current_gesture = "DRAW"

                    # =====================================
                    # HIGHLIGHT
                    # =====================================

                    elif g_name == "HIGHLIGHT" and gesture[2]:

                        coords = self.map_gesture_to_display(
                            gesture[2],
                            display
                        )

                        if coords:

                            x, y = coords

                            if self.highlight_start:

                                display = self.ar_overlay.draw_highlight(
                                    display,
                                    self.highlight_start,
                                    (x, y)
                                )

                            else:

                                self.highlight_start = (x, y)

                            self.current_gesture = "HIGHLIGHT"

                    # =====================================
                    # NEXT
                    # =====================================

                    elif g_name == "NEXT":

                        if (
                            current_time -
                            self.last_slide_change
                            > self.slide_debounce
                        ):

                            if self.presentation_engine.next_slide():

                                self.last_slide_change = current_time

                                self.ar_overlay.clear_all_annotations()

                                self.show_status(
                                    "➡️ Next Slide"
                                )

                    # =====================================
                    # PREV
                    # =====================================

                    elif g_name == "PREV":

                        if (
                            current_time -
                            self.last_slide_change
                            > self.slide_debounce
                        ):

                            if self.presentation_engine.previous_slide():

                                self.last_slide_change = current_time

                                self.ar_overlay.clear_all_annotations()

                                self.show_status(
                                    "⬅️ Previous Slide"
                                )

                    # =====================================
                    # RESET
                    # =====================================

                    elif g_name == "RESET":

                        self.ar_overlay.clear_all_annotations()

                        self.current_line_start = None
                        self.highlight_start = None

                        self.show_status("🗑️ Cleared")

                    # =====================================
                    # STANDBY
                    # =====================================

                    elif g_name == "STANDBY":

                        self.current_gesture = "STANDBY"

                        self.current_line_start = None
                        self.highlight_start = None

                        self.prev_x = None
                        self.prev_y = None

                # -----------------------------------------
                # PERSISTENT OBJECTS
                # -----------------------------------------

                if display is not None and display.size > 0:

                    display = self.ar_overlay.draw_all_drawings(
                        display
                    )

                    display = self.ar_overlay.draw_all_highlights(
                        display
                    )

                    display = self.ar_overlay.draw_grid(
                        display
                    )

                    display = self.ar_overlay.draw_timer(
                        display,
                        time.time() - self.session_start
                    )

                    display = self.ar_overlay.add_holographic_effect(
                        display
                    )

                # -----------------------------------------
                # DISPLAY
                # -----------------------------------------

                frame_placeholder.image(
                    cv2.cvtColor(display, cv2.COLOR_BGR2RGB),
                    channels="RGB",
                    use_container_width=True
                )

                # -----------------------------------------
                # MODE UI
                # -----------------------------------------

                mode_box.markdown(
                    f"""
                    <div style="
                        text-align:center;
                        padding:20px;
                        background:#1a1a1a;
                        border-radius:12px;
                    ">

                        <div style="font-size:3rem;">
                            {self.get_gesture_icon(self.current_gesture)}
                        </div>

                        <div style="
                            color:#00ff88;
                            font-size:1.2rem;
                            font-weight:bold;
                        ">
                            {self.current_gesture}
                        </div>

                    </div>
                    """,
                    unsafe_allow_html=True
                )

                # -----------------------------------------
                # FPS
                # -----------------------------------------

                fps_metric.metric(
                    "FPS",
                    f"{int(gesture_data.get('fps', 0))}"
                )

                # -----------------------------------------
                # STATUS
                # -----------------------------------------

                if (
                    self.status_message and
                    time.time() - self.status_time < 1.5
                ):

                    status_container.info(
                        self.status_message
                    )

                else:

                    status_container.empty()

                cv2.waitKey(1)

                time.sleep(0.01)

        except Exception as e:

            st.error(f"❌ Runtime Error: {e}")

            traceback.print_exc()

        finally:

            if self.camera:

                self.camera.release()

                cv2.destroyAllWindows()


# =========================================================
# ENTRY POINT
# =========================================================

if __name__ == "__main__":

    presenter = HoloPresenter()

    presenter.run()