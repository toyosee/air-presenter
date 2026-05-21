"""
AR OVERLAY ENGINE
Production-safe overlay renderer
"""

import cv2
import numpy as np
import time


class AROverlay:

    def __init__(self):

        self.drawing_lines = []
        self.highlights = []

    # =====================================================
    # LASER POINTER
    # =====================================================

    def draw_laser(self, frame, x, y):

        overlay = frame.copy()

        cv2.circle(
            overlay,
            (x, y),
            18,
            (0, 0, 255),
            -1
        )

        cv2.circle(
            overlay,
            (x, y),
            35,
            (0, 0, 255),
            2
        )

        frame = cv2.addWeighted(
            overlay,
            0.45,
            frame,
            0.55,
            0
        )

        return frame

    # =====================================================
    # DRAW LINE
    # =====================================================

    def draw_line_on_slide(
        self,
        frame,
        start_point,
        end_point,
        color=(0, 255, 255),
        thickness=3
    ):

        if (
            frame is None or
            start_point is None or
            end_point is None
        ):
            return frame

        cv2.line(
            frame,
            start_point,
            end_point,
            color,
            thickness,
            cv2.LINE_AA
        )

        return frame

    # =====================================================
    # STORE DRAWING
    # =====================================================

    def add_drawing_line(
        self,
        start_point,
        end_point,
        color=(0, 255, 255),
        thickness=3
    ):

        self.drawing_lines.append({

            "start": start_point,
            "end": end_point,
            "color": color,
            "thickness": thickness
        })

    # =====================================================
    # PERSISTENT DRAWINGS
    # =====================================================

    def draw_all_drawings(self, frame):

        for line in self.drawing_lines:

            cv2.line(
                frame,
                line["start"],
                line["end"],
                line["color"],
                line["thickness"],
                cv2.LINE_AA
            )

        return frame

    # =====================================================
    # HIGHLIGHT
    # =====================================================

    def draw_highlight(
        self,
        frame,
        start_point,
        end_point,
        color=(0, 255, 255)
    ):

        if (
            start_point is None or
            end_point is None
        ):
            return frame

        overlay = frame.copy()

        x1, y1 = start_point
        x2, y2 = end_point

        cv2.rectangle(
            overlay,
            (x1, y1),
            (x2, y2),
            color,
            -1
        )

        frame = cv2.addWeighted(
            overlay,
            0.25,
            frame,
            0.75,
            0
        )

        return frame

    # =====================================================
    # STORE HIGHLIGHT
    # =====================================================

    def add_highlight(
        self,
        start_point,
        end_point,
        color=(0, 255, 255)
    ):

        self.highlights.append({

            "start": start_point,
            "end": end_point,
            "color": color
        })

    # =====================================================
    # PERSISTENT HIGHLIGHTS
    # =====================================================

    def draw_all_highlights(self, frame):

        for hl in self.highlights:

            overlay = frame.copy()

            cv2.rectangle(
                overlay,
                hl["start"],
                hl["end"],
                hl["color"],
                -1
            )

            frame = cv2.addWeighted(
                overlay,
                0.20,
                frame,
                0.80,
                0
            )

        return frame

    # =====================================================
    # GRID
    # =====================================================

    def draw_grid(self, frame):

        h, w = frame.shape[:2]

        color = (40, 40, 40)

        for x in range(0, w, 80):

            cv2.line(
                frame,
                (x, 0),
                (x, h),
                color,
                1
            )

        for y in range(0, h, 80):

            cv2.line(
                frame,
                (0, y),
                (w, y),
                color,
                1
            )

        return frame

    # =====================================================
    # TIMER
    # =====================================================

    def draw_timer(self, frame, seconds):

        mins = int(seconds // 60)
        secs = int(seconds % 60)

        text = f"{mins:02}:{secs:02}"

        cv2.putText(
            frame,
            text,
            (20, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            1,
            (0, 255, 255),
            2
        )

        return frame

    # =====================================================
    # HOLOGRAPHIC EFFECT
    # =====================================================

    def add_holographic_effect(self, frame):

        overlay = np.full_like(frame, (20, 10, 0))

        frame = cv2.addWeighted(
            frame,
            0.92,
            overlay,
            0.08,
            0
        )

        return frame

    # =====================================================
    # CLEAR
    # =====================================================

    def clear_all_annotations(self):

        self.drawing_lines.clear()
        self.highlights.clear()