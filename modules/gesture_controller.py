"""
ADVANCED GESTURE CONTROLLER
Production-Stable Gesture Engine for T.O.Y.O. Holo Presenter

FIXES
-----
✅ Removed deprecated mp.solutions dependency
✅ MediaPipe Tasks API only
✅ Fixed startup crashes
✅ Fixed "list index out of range"
✅ Safe detector initialization
✅ Stable gesture smoothing
✅ Swipe stabilization
✅ Pinch zoom
✅ FPS smoothing
✅ Production-safe cleanup
"""

import cv2
import math
import time
import numpy as np
import mediapipe as mp

from collections import deque, Counter
from mediapipe.tasks import python
from mediapipe.tasks.python import vision


class GestureController:

    def __init__(
        self,
        model_path="hand_landmarker.task",
        max_hands=2
    ):

        self.model_path = model_path
        self.max_hands = max_hands

        self.detector = None

        # FPS
        self.prev_time = time.time()
        self.fps = 0.0

        # Gesture smoothing
        self.gesture_buffer = deque(maxlen=7)

        # Position smoothing
        self.position_smoothing = 0.75
        self.smoothed_positions = {}

        # Drawing tracking
        self.prev_positions = {}

        # Pinch zoom
        self.prev_pinch_distance = None

        # Swipe tracking
        self.swipe_data = {}

        # Cooldown
        self.last_action_time = 0
        self.action_cooldown = 0.7

        # Confidence
        self.min_confidence = 0.65

        # Initialize detector
        self.initialize_detector()

    # =========================================================
    # INITIALIZE DETECTOR
    # =========================================================

    def initialize_detector(self):

        try:

            base_options = python.BaseOptions(
                model_asset_path=self.model_path
            )

            options = vision.HandLandmarkerOptions(
                base_options=base_options,
                running_mode=vision.RunningMode.VIDEO,
                num_hands=self.max_hands,
                min_hand_detection_confidence=0.65,
                min_hand_presence_confidence=0.65,
                min_tracking_confidence=0.65
            )

            self.detector = vision.HandLandmarker.create_from_options(
                options
            )

            print("[INFO] Gesture detector initialized.")

        except Exception as e:

            print(f"[ERROR] Failed to initialize detector: {e}")
            self.detector = None

    # =========================================================
    # DISTANCE
    # =========================================================

    @staticmethod
    def calculate_distance(p1, p2):

        return math.sqrt(
            (p1[0] - p2[0]) ** 2 +
            (p1[1] - p2[1]) ** 2
        )

    # =========================================================
    # LANDMARK EXTRACTION
    # =========================================================

    def get_finger_positions(self, hand_landmarks):

        if not hand_landmarks or len(hand_landmarks) < 21:
            return None

        return {

            "thumb_tip": (
                hand_landmarks[4].x,
                hand_landmarks[4].y
            ),

            "index_tip": (
                hand_landmarks[8].x,
                hand_landmarks[8].y
            ),

            "middle_tip": (
                hand_landmarks[12].x,
                hand_landmarks[12].y
            ),

            "ring_tip": (
                hand_landmarks[16].x,
                hand_landmarks[16].y
            ),

            "pinky_tip": (
                hand_landmarks[20].x,
                hand_landmarks[20].y
            ),

            "index_mcp": (
                hand_landmarks[5].x,
                hand_landmarks[5].y
            ),

            "wrist": (
                hand_landmarks[0].x,
                hand_landmarks[0].y
            )
        }

    # =========================================================
    # POSITION SMOOTHING
    # =========================================================

    def smooth_position(self, hand_id, position):

        x, y = position

        if hand_id not in self.smoothed_positions:

            self.smoothed_positions[hand_id] = (x, y)
            return x, y

        prev_x, prev_y = self.smoothed_positions[hand_id]

        smooth_x = (
            prev_x * self.position_smoothing +
            x * (1 - self.position_smoothing)
        )

        smooth_y = (
            prev_y * self.position_smoothing +
            y * (1 - self.position_smoothing)
        )

        self.smoothed_positions[hand_id] = (
            smooth_x,
            smooth_y
        )

        return smooth_x, smooth_y

    # =========================================================
    # FINGER DETECTION
    # =========================================================

    def detect_finger_state(self, hand_landmarks):

        if not hand_landmarks or len(hand_landmarks) < 21:

            return {
                "thumb": False,
                "index": False,
                "middle": False,
                "ring": False,
                "pinky": False
            }

        fingers = {}

        fingers["thumb"] = (
            abs(hand_landmarks[4].x - hand_landmarks[3].x) > 0.04
        )

        fingers["index"] = (
            hand_landmarks[8].y <
            hand_landmarks[6].y - 0.03
        )

        fingers["middle"] = (
            hand_landmarks[12].y <
            hand_landmarks[10].y - 0.03
        )

        fingers["ring"] = (
            hand_landmarks[16].y <
            hand_landmarks[14].y - 0.03
        )

        fingers["pinky"] = (
            hand_landmarks[20].y <
            hand_landmarks[18].y - 0.03
        )

        return fingers

    # =========================================================
    # OK SIGN
    # =========================================================

    def detect_ok_sign(self, positions):

        if positions is None:
            return False

        thumb = positions["thumb_tip"]
        index = positions["index_tip"]

        dist = self.calculate_distance(
            thumb,
            index
        )

        return dist < 0.05

    # =========================================================
    # PINCH ZOOM
    # =========================================================

    def detect_pinch_zoom(self, hands):

        if hands is None or len(hands) < 2:
            self.prev_pinch_distance = None
            return None

        try:

            p1 = (
                hands[0][8].x,
                hands[0][8].y
            )

            p2 = (
                hands[1][8].x,
                hands[1][8].y
            )

            distance = self.calculate_distance(p1, p2)

            if self.prev_pinch_distance is None:

                self.prev_pinch_distance = distance
                return None

            delta = distance - self.prev_pinch_distance

            self.prev_pinch_distance = distance

            if abs(delta) < 0.01:
                return None

            direction = (
                "ZOOM_IN"
                if delta > 0
                else "ZOOM_OUT"
            )

            return (
                "PINCH",
                {
                    "direction": direction,
                    "delta": delta,
                    "distance": distance
                }
            )

        except Exception:
            return None

    # =========================================================
    # SWIPE
    # =========================================================

    def detect_swipe(self, hand_id, current_x):

        current_time = time.time()

        if hand_id not in self.swipe_data:

            self.swipe_data[hand_id] = {
                "start_x": current_x,
                "start_time": current_time
            }

            return None

        data = self.swipe_data[hand_id]

        dx = current_x - data["start_x"]
        dt = current_time - data["start_time"]

        velocity = abs(dx) / max(dt, 0.001)

        if abs(dx) > 0.22 and velocity > 1.1:

            direction = (
                "RIGHT"
                if dx > 0
                else "LEFT"
            )

            self.swipe_data[hand_id] = {
                "start_x": current_x,
                "start_time": current_time
            }

            if (
                current_time - self.last_action_time >
                self.action_cooldown
            ):

                self.last_action_time = current_time

                return f"SWIPE_{direction}"

        return None

    # =========================================================
    # GESTURE ENGINE
    # =========================================================

    def get_gesture(self, fingers, positions):

        current_time = time.time()

        if (
            fingers["thumb"] and
            fingers["index"] and
            self.detect_ok_sign(positions)
        ):

            if current_time - self.last_action_time > self.action_cooldown:

                self.last_action_time = current_time
                return "RESET"

        if (
            fingers["index"] and
            fingers["middle"] and
            not fingers["thumb"]
        ):
            return "DRAW"

        if (
            fingers["thumb"] and
            fingers["index"] and
            not fingers["middle"]
        ):
            return "HIGHLIGHT"

        if (
            fingers["index"] and
            not fingers["middle"] and
            not fingers["thumb"]
        ):
            return "LASER"

        if all(fingers.values()):

            if current_time - self.last_action_time > self.action_cooldown:

                self.last_action_time = current_time
                return "NEXT"

        if (
            fingers["thumb"] and
            not fingers["index"] and
            not fingers["middle"]
        ):

            if current_time - self.last_action_time > self.action_cooldown:

                self.last_action_time = current_time
                return "PREV"

        if not any(fingers.values()):
            return "STANDBY"

        return "IDLE"

    # =========================================================
    # STABILIZER
    # =========================================================

    def stabilize_gesture(self, gesture):

        self.gesture_buffer.append(gesture)

        counter = Counter(self.gesture_buffer)

        return counter.most_common(1)[0][0]

    # =========================================================
    # MAIN FRAME PROCESSOR
    # =========================================================

    def process_frame(self, frame):

        current_time = time.time()

        if frame is None or self.detector is None:

            return {
                "detected": False,
                "hands": [],
                "gestures": [],
                "fps": self.fps,
                "timestamp": current_time
            }

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb
        )

        try:

            results = self.detector.detect_for_video(
                mp_image,
                int(current_time * 1000)
            )

        except Exception as e:

            print(f"[ERROR] Detection failed: {e}")

            return {
                "detected": False,
                "hands": [],
                "gestures": [],
                "fps": self.fps,
                "timestamp": current_time
            }

        instant_fps = 1 / max(
            current_time - self.prev_time,
            0.001
        )

        self.fps = (
            self.fps * 0.9 +
            instant_fps * 0.1
        )

        self.prev_time = current_time

        if (
            not results or
            not results.hand_landmarks
        ):

            return {
                "detected": False,
                "hands": [],
                "gestures": [],
                "fps": self.fps,
                "timestamp": current_time
            }

        gestures = []
        hand_data = []

        pinch_result = self.detect_pinch_zoom(
            results.hand_landmarks
        )

        if pinch_result:

            gestures.append(
                (
                    pinch_result[0],
                    -1,
                    None,
                    pinch_result[1]
                )
            )

        for idx, hand_lms in enumerate(results.hand_landmarks):

            try:

                positions = self.get_finger_positions(hand_lms)

                if positions is None:
                    continue

                smooth_x, smooth_y = self.smooth_position(
                    idx,
                    positions["index_tip"]
                )

                positions["index_tip"] = (
                    smooth_x,
                    smooth_y
                )

                fingers = self.detect_finger_state(hand_lms)

                gesture = self.get_gesture(
                    fingers,
                    positions
                )

                stable_gesture = self.stabilize_gesture(
                    gesture
                )

                if stable_gesture == "LASER":

                    gestures.append(
                        (
                            "LASER",
                            idx,
                            positions["index_tip"],
                            {}
                        )
                    )

                if stable_gesture == "HIGHLIGHT":

                    gestures.append(
                        (
                            "HIGHLIGHT",
                            idx,
                            positions["index_tip"],
                            {}
                        )
                    )

                if stable_gesture == "DRAW":

                    prev = self.prev_positions.get(idx)

                    if prev:

                        gestures.append(
                            (
                                "DRAW_LINE",
                                idx,
                                (
                                    prev,
                                    positions["index_tip"]
                                ),
                                {}
                            )
                        )

                    self.prev_positions[idx] = (
                        positions["index_tip"]
                    )

                    gestures.append(
                        (
                            "DRAW",
                            idx,
                            positions["index_tip"],
                            {}
                        )
                    )

                else:

                    if idx in self.prev_positions:
                        del self.prev_positions[idx]

                if stable_gesture in [
                    "NEXT",
                    "PREV",
                    "RESET",
                    "STANDBY"
                ]:

                    gestures.append(
                        (
                            stable_gesture,
                            idx,
                            None,
                            {}
                        )
                    )

                swipe = self.detect_swipe(
                    idx,
                    smooth_x
                )

                if swipe:

                    gestures.append(
                        (
                            swipe,
                            idx,
                            None,
                            {}
                        )
                    )

                hand_data.append({

                    "hand_id": idx,
                    "gesture": stable_gesture,
                    "positions": positions,
                    "fingers": fingers,
                    "x": smooth_x,
                    "y": smooth_y,
                    "timestamp": current_time
                })

            except Exception as e:

                print(f"[WARNING] Hand processing failed: {e}")

        return {

            "detected": len(hand_data) > 0,
            "hands": hand_data,
            "gestures": gestures,
            "fps": self.fps,
            "timestamp": current_time
        }

    # =========================================================
    # VISUALIZATION
    # =========================================================

    def draw_hand_visualization(
        self,
        frame,
        hand_data
    ):

        if frame is None:
            return frame

        h, w = frame.shape[:2]

        color_map = {

            "DRAW": (0, 255, 255),
            "LASER": (0, 0, 255),
            "HIGHLIGHT": (0, 255, 0),
            "NEXT": (255, 255, 0),
            "PREV": (255, 0, 255),
            "RESET": (0, 200, 255),
            "STANDBY": (120, 120, 120),
            "IDLE": (255, 255, 255)
        }

        for hand in hand_data.get("hands", []):

            gesture = hand["gesture"]

            x = int(hand["x"] * w)
            y = int(hand["y"] * h)

            color = color_map.get(
                gesture,
                (255, 255, 255)
            )

            cv2.circle(
                frame,
                (x, y),
                8,
                color,
                -1
            )

            cv2.putText(
                frame,
                gesture,
                (x + 10, y - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                color,
                2
            )

        cv2.putText(
            frame,
            f"FPS: {int(self.fps)}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        return frame

    # =========================================================
    # CLEANUP
    # =========================================================

    def close(self):

        try:

            if self.detector:
                self.detector.close()

        except Exception:
            pass

    def __del__(self):

        self.close()