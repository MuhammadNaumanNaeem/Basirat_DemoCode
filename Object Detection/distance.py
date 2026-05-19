# SpecificObject/distance_direction.py

import math


class DistanceDirectionCalculator:

    # ================= SETTINGS =================

    CENTER_THRESHOLD = 35

    # Used to convert pixel movement to meters
    CALIBRATION_DISTANCE_METERS = 0.8

    # ================= DIRECTION =================

    @staticmethod
    def get_direction_by_angle(
            ref_cx,
            ref_cy,
            obj_cx,
            obj_cy,
    ):

        dx = obj_cx - ref_cx

        dy = obj_cy - ref_cy

        angle = math.degrees(
            math.atan2(dy, dx)
        )

        # ================= RIGHT =================

        if -22.5 < angle <= 22.5:
            return "right"

        # ================= BOTTOM RIGHT =================

        elif 22.5 < angle <= 67.5:
            return "bottom-right"

        # ================= DOWN =================

        elif 67.5 < angle <= 112.5:
            return "down"

        # ================= BOTTOM LEFT =================

        elif 112.5 < angle <= 157.5:
            return "bottom-left"

        # ================= LEFT =================

        elif angle > 157.5 or angle <= -157.5:
            return "left"

        # ================= TOP LEFT =================

        elif -157.5 < angle <= -112.5:
            return "top-left"

        # ================= UP =================

        elif -112.5 < angle <= -67.5:
            return "up"

        # ================= TOP RIGHT =================

        elif -67.5 < angle <= -22.5:
            return "top-right"

        return "unknown"

    # ================= DISTANCE =================

    @classmethod
    def calculate_distance_and_direction(
            cls,
            ref_cx,
            ref_cy,
            obj_cx,
            obj_cy,
            w_pixels=100,
    ):

        # ================= SAFETY =================

        if w_pixels <= 0:
            w_pixels = 100

        # ================= DISTANCE IN PIXELS =================

        dx = obj_cx - ref_cx

        dy = obj_cy - ref_cy

        distance_px = math.hypot(dx, dy)

        # ================= PIXEL -> METERS =================

        calibration_factor = (
                cls.CALIBRATION_DISTANCE_METERS
                / w_pixels
        )

        distance_m = (
                distance_px
                * calibration_factor
        )

        # Prevent unrealistic values
        distance_m = max(0.0, distance_m)

        # ================= CENTER CHECK =================

        if distance_px < cls.CENTER_THRESHOLD:

            direction = "center"

        else:

            direction = cls.get_direction_by_angle(
                ref_cx,
                ref_cy,
                obj_cx,
                obj_cy,
            )

        # ================= RETURN =================

        return (
            round(distance_px, 1),
            round(distance_m, 2),
            direction,
        )