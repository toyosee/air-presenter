"""
ADVANCED ANALYTICS TRACKER
Production-grade analytics system for
T.O.Y.O. HOLO PRESENTER

FEATURES
--------
✅ Real-time engagement tracking
✅ Slide timing analytics
✅ Gesture analytics
✅ Session analytics
✅ Heatmap-ready tracking
✅ Event timeline logging
✅ Performance metrics
✅ JSON export
✅ CSV export
✅ DataFrame support
✅ Attention scoring
✅ Idle detection
✅ Presenter activity tracking
✅ Thread-safe architecture
"""

import time
import json
import threading
import pandas as pd

from datetime import datetime
from collections import defaultdict, deque


class AnalyticsTracker:

    # =========================================================
    # INIT
    # =========================================================

    def __init__(self):

        self.lock = threading.Lock()

        self.reset()

    # =========================================================
    # RESET SESSION
    # =========================================================

    def reset(self):

        with self.lock:

            # -------------------------------------------------
            # SESSION
            # -------------------------------------------------

            self.session_start = time.time()

            self.session_end = None

            self.presentation_title = ""

            self.presenter_name = ""

            # -------------------------------------------------
            # SLIDE ANALYTICS
            # -------------------------------------------------

            self.slide_views = defaultdict(int)

            self.slide_duration = defaultdict(float)

            self.slide_entry_time = time.time()

            self.current_slide = 0

            self.slide_transition_count = 0

            # -------------------------------------------------
            # GESTURE ANALYTICS
            # -------------------------------------------------

            self.gesture_counts = defaultdict(int)

            self.gesture_log = []

            self.gesture_timeline = deque(maxlen=5000)

            # -------------------------------------------------
            # POINTER TRACKING
            # -------------------------------------------------

            self.pointer_heatmap = []

            # -------------------------------------------------
            # ATTENTION & ENGAGEMENT
            # -------------------------------------------------

            self.attention_score = 100.0

            self.engagement_score = 0.0

            self.idle_time = 0.0

            self.last_activity_time = time.time()

            # -------------------------------------------------
            # PERFORMANCE
            # -------------------------------------------------

            self.fps_log = deque(maxlen=1000)

            self.avg_fps = 0

            # -------------------------------------------------
            # EVENT SYSTEM
            # -------------------------------------------------

            self.events = []

            # -------------------------------------------------
            # SYSTEM STATS
            # -------------------------------------------------

            self.total_interactions = 0

            self.total_draw_actions = 0

            self.total_highlights = 0

            self.total_laser_usage = 0

    # =========================================================
    # EVENT LOGGER
    # =========================================================

    def log_event(self, event_type, data=None):

        if data is None:
            data = {}

        event = {

            "timestamp": time.time(),

            "datetime":
                datetime.now().isoformat(),

            "type":
                event_type,

            "data":
                data
        }

        self.events.append(event)

    # =========================================================
    # TRACK FPS
    # =========================================================

    def track_fps(self, fps):

        with self.lock:

            self.fps_log.append(fps)

            if len(self.fps_log) > 0:

                self.avg_fps = sum(
                    self.fps_log
                ) / len(self.fps_log)

    # =========================================================
    # TRACK SLIDE CHANGE
    # =========================================================

    def slide_changed(self, new_slide_index):

        with self.lock:

            current_time = time.time()

            # -------------------------------------------------
            # RECORD PREVIOUS SLIDE DURATION
            # -------------------------------------------------

            elapsed = current_time - self.slide_entry_time

            self.slide_duration[
                self.current_slide
            ] += elapsed

            # -------------------------------------------------
            # UPDATE CURRENT SLIDE
            # -------------------------------------------------

            previous_slide = self.current_slide

            self.current_slide = new_slide_index

            self.slide_views[new_slide_index] += 1

            self.slide_entry_time = current_time

            self.slide_transition_count += 1

            # -------------------------------------------------
            # LOG EVENT
            # -------------------------------------------------

            self.log_event(

                "slide_change",

                {

                    "from": previous_slide,

                    "to": new_slide_index,

                    "duration_previous":
                        elapsed
                }
            )

    # =========================================================
    # TRACK GESTURE
    # =========================================================

    def gesture_performed(

        self,
        gesture_name,
        hand_count=1,
        confidence=1.0

    ):

        with self.lock:

            current_time = time.time()

            # -------------------------------------------------
            # TRACK ACTIVITY
            # -------------------------------------------------

            self.last_activity_time = current_time

            self.total_interactions += 1

            # -------------------------------------------------
            # COUNT GESTURE
            # -------------------------------------------------

            self.gesture_counts[
                gesture_name
            ] += 1

            # -------------------------------------------------
            # SPECIAL COUNTS
            # -------------------------------------------------

            if gesture_name == "DRAW":

                self.total_draw_actions += 1

            elif gesture_name == "HIGHLIGHT":

                self.total_highlights += 1

            elif gesture_name == "LASER":

                self.total_laser_usage += 1

            # -------------------------------------------------
            # GESTURE ENTRY
            # -------------------------------------------------

            entry = {

                "timestamp": current_time,

                "gesture": gesture_name,

                "hands": hand_count,

                "confidence": confidence,

                "slide": self.current_slide
            }

            self.gesture_log.append(entry)

            self.gesture_timeline.append(entry)

            # -------------------------------------------------
            # ATTENTION MODEL
            # -------------------------------------------------

            self.update_attention_score(
                gesture_name
            )

    # =========================================================
    # ATTENTION MODEL
    # =========================================================

    def update_attention_score(
        self,
        gesture_name
    ):

        active_gestures = {

            "LASER",
            "DRAW",
            "HIGHLIGHT",
            "PINCH"
        }

        navigation_gestures = {

            "NEXT",
            "PREV"
        }

        idle_gestures = {

            "STANDBY",
            "IDLE"
        }

        if gesture_name in active_gestures:

            self.attention_score += 1.2

        elif gesture_name in navigation_gestures:

            self.attention_score += 0.5

        elif gesture_name in idle_gestures:

            self.attention_score -= 0.8

        self.attention_score = max(
            0,
            min(100, self.attention_score)
        )

    # =========================================================
    # POINTER TRACKING
    # =========================================================

    def track_pointer(self, x, y):

        self.pointer_heatmap.append({

            "x": x,
            "y": y,
            "timestamp": time.time(),
            "slide": self.current_slide
        })

        # Prevent unbounded growth

        if len(self.pointer_heatmap) > 10000:

            self.pointer_heatmap = (
                self.pointer_heatmap[-5000:]
            )

    # =========================================================
    # IDLE DETECTION
    # =========================================================

    def update_idle_time(self):

        current_time = time.time()

        idle_duration = (
            current_time - self.last_activity_time
        )

        if idle_duration > 3:

            self.idle_time += 0.03

    # =========================================================
    # ENGAGEMENT SCORE
    # =========================================================

    def calculate_engagement_score(self):

        unique_gestures = len(
            self.gesture_counts
        )

        total_gestures = sum(
            self.gesture_counts.values()
        )

        session_duration = (
            time.time() - self.session_start
        )

        gesture_score = min(
            35,
            total_gestures * 0.5
        )

        variety_score = min(
            30,
            unique_gestures * 5
        )

        activity_score = min(
            20,
            session_duration / 60
        )

        attention_score = (
            self.attention_score * 0.15
        )

        score = (

            gesture_score +
            variety_score +
            activity_score +
            attention_score
        )

        self.engagement_score = max(
            0,
            min(100, score)
        )

        return round(
            self.engagement_score,
            2
        )

    # =========================================================
    # GET MOST USED GESTURE
    # =========================================================

    def get_most_used_gesture(self):

        if not self.gesture_counts:

            return ("NONE", 0)

        return max(

            self.gesture_counts.items(),

            key=lambda x: x[1]
        )

    # =========================================================
    # SESSION DURATION
    # =========================================================

    def get_session_duration(self):

        return (
            time.time() - self.session_start
        )

    # =========================================================
    # SUMMARY
    # =========================================================

    def get_summary(self):

        with self.lock:

            self.update_idle_time()

            engagement = (
                self.calculate_engagement_score()
            )

            most_used = (
                self.get_most_used_gesture()
            )

            total_slide_time = sum(
                self.slide_duration.values()
            )

            avg_slide_duration = (

                total_slide_time /
                max(1, len(self.slide_duration))
            )

            return {

                # ---------------------------------------------
                # SESSION
                # ---------------------------------------------

                "session_duration":
                    self.get_session_duration(),

                "presentation_title":
                    self.presentation_title,

                # ---------------------------------------------
                # SLIDES
                # ---------------------------------------------

                "slides_viewed":
                    len(self.slide_views),

                "slide_views":
                    dict(self.slide_views),

                "avg_slide_duration":
                    avg_slide_duration,

                "slide_transition_count":
                    self.slide_transition_count,

                # ---------------------------------------------
                # GESTURES
                # ---------------------------------------------

                "total_gestures":
                    sum(
                        self.gesture_counts.values()
                    ),

                "unique_gestures":
                    len(self.gesture_counts),

                "gesture_breakdown":
                    dict(self.gesture_counts),

                "most_used_gesture":
                    most_used[0],

                # ---------------------------------------------
                # ENGAGEMENT
                # ---------------------------------------------

                "attention_score":
                    round(
                        self.attention_score,
                        2
                    ),

                "engagement_score":
                    engagement,

                "idle_time":
                    round(self.idle_time, 2),

                # ---------------------------------------------
                # POINTER
                # ---------------------------------------------

                "pointer_events":
                    len(self.pointer_heatmap),

                # ---------------------------------------------
                # PERFORMANCE
                # ---------------------------------------------

                "average_fps":
                    round(self.avg_fps, 2),

                # ---------------------------------------------
                # INTERACTION
                # ---------------------------------------------

                "draw_actions":
                    self.total_draw_actions,

                "highlight_actions":
                    self.total_highlights,

                "laser_usage":
                    self.total_laser_usage
            }

    # =========================================================
    # EXPORT JSON
    # =========================================================

    def export_json(self, filename=None):

        if filename is None:

            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )

            filename = (
                f"analytics_report_{timestamp}.json"
            )

        report = {

            "summary":
                self.get_summary(),

            "events":
                self.events,

            "gesture_log":
                self.gesture_log,

            "pointer_heatmap":
                self.pointer_heatmap
        }

        with open(filename, "w") as f:

            json.dump(

                report,
                f,
                indent=4
            )

        return filename

    # =========================================================
    # EXPORT CSV
    # =========================================================

    def export_csv(self, filename=None):

        if filename is None:

            timestamp = datetime.now().strftime(
                "%Y%m%d_%H%M%S"
            )

            filename = (
                f"analytics_report_{timestamp}.csv"
            )

        df = pd.DataFrame(
            self.gesture_log
        )

        df.to_csv(
            filename,
            index=False
        )

        return filename

    # =========================================================
    # EXPORT DATAFRAME
    # =========================================================

    def get_dataframe(self):

        return pd.DataFrame(
            self.gesture_log
        )

    # =========================================================
    # FINALIZE SESSION
    # =========================================================

    def finalize_session(self):

        self.session_end = time.time()

        # Record final slide duration

        elapsed = (

            self.session_end -
            self.slide_entry_time
        )

        self.slide_duration[
            self.current_slide
        ] += elapsed

        self.log_event(

            "session_end",

            {

                "duration":
                    self.get_session_duration()
            }
        )