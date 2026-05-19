import json
import base64
import tempfile
import os
import asyncio

from PIL import Image

from channels.generic.websocket import AsyncWebsocketConsumer

from .distance_direction import DistanceDirectionCalculator
from .yolo_detector import run_detection, get_all_classes


# ================= THREAD HELPER =================

async def run_detection_thread(image_path):
    return await asyncio.to_thread(
        run_detection,
        image_path,
    )


# ================= CONSUMER =================

class GlobalConsumer(AsyncWebsocketConsumer):

    # ================= CONNECT =================

    async def connect(self):

        await self.accept()

        print("WEBSOCKET CONNECTED")

        await self.send_json({
            "status": "connected",
            "message": "WebSocket connected"
        })

    # ================= DISCONNECT =================

    async def disconnect(self, close_code):

        print(f"WEBSOCKET DISCONNECTED: {close_code}")

    # ================= RECEIVE =================

    async def receive(self, text_data=None, bytes_data=None):

        try:

            if text_data is None:
                return

            # ================= JSON =================

            try:
                data = json.loads(text_data)

            except Exception as e:

                await self.send_json({
                    "error": f"Invalid JSON: {str(e)}"
                })

                return

            module = data.get("module")

            # ================= MODULE CHECK =================

            if module != "specific_object":

                await self.send_json({
                    "module": module,
                    "status": "ignored"
                })

                return

            # ================= INPUTS =================

            object_name = (
                    data.get("object_name", "")
                    .strip()
                    .lower()
            )

            image_b64 = data.get("image_base64")

            w_pixels = float(
                data.get("w_pixels", 100)
            )

            if not object_name:

                await self.send_json({
                    "error": "object_name required"
                })

                return

            if not image_b64:

                await self.send_json({
                    "error": "image_base64 required"
                })

                return

            print(f"SEARCHING OBJECT: {object_name}")

            # ================= TEMP FILES =================

            tmp_path = None

            resized_path = None

            try:

                # ================= DECODE IMAGE =================

                img_bytes = base64.b64decode(image_b64)

                with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=".jpg"
                ) as temp_file:

                    temp_file.write(img_bytes)

                    tmp_path = temp_file.name

                # ================= OPEN IMAGE =================

                img = Image.open(tmp_path)

                img = img.convert("RGB")

                # Resize for YOLO
                img = img.resize((640, 640))

                # ================= SAVE RESIZED =================

                with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix="_resized.jpg"
                ) as resized_temp:

                    img.save(
                        resized_temp.name,
                        format="JPEG",
                        quality=80,
                    )

                    resized_path = resized_temp.name

                # ================= RUN DETECTION =================

                results = await run_detection_thread(
                    resized_path
                )

                all_classes = get_all_classes()

                best_detection = None

                best_confidence = 0.0

                # ================= DETECTION LOOP =================

                for result in results:

                    if not hasattr(result, "boxes"):
                        continue

                    for box in result.boxes:

                        try:

                            cls_id = int(box.cls[0])

                            confidence = float(box.conf[0])

                            detected_name = (
                                all_classes[cls_id]
                                .lower()
                            )

                            # Skip other objects
                            if detected_name != object_name:
                                continue

                            # Better confidence filter
                            if confidence < 0.40:
                                continue

                            # Keep best match
                            if confidence <= best_confidence:
                                continue

                            x1, y1, x2, y2 = (
                                box.xyxy[0].tolist()
                            )

                            obj_cx = (x1 + x2) / 2

                            obj_cy = (y1 + y2) / 2

                            # ================= REFERENCE CENTER =================

                            ref_cx = 640 / 2

                            ref_cy = 640 / 2

                            # ================= DISTANCE =================

                            (
                                distance_px,
                                distance_m,
                                direction
                            ) = DistanceDirectionCalculator.calculate_distance_and_direction(
                                ref_cx,
                                ref_cy,
                                obj_cx,
                                obj_cy,
                                w_pixels
                            )

                            # ================= GUIDANCE =================

                            offset_x = obj_cx - ref_cx

                            if abs(offset_x) < 40:

                                guidance = "Move Forward"

                            elif offset_x > 0:

                                guidance = "Adjust Right"

                            else:

                                guidance = "Adjust Left"

                            # ================= MESSAGE =================

                            if direction == "center":

                                if distance_m > 0.5:

                                    message = (
                                        f"{detected_name.capitalize()} ahead. "
                                        f"Move forward."
                                    )

                                else:

                                    message = (
                                        f"You reached the "
                                        f"{detected_name.capitalize()}."
                                    )

                            else:

                                message = (
                                    f"{detected_name.capitalize()} "
                                    f"is {direction}. "
                                    f"{guidance}."
                                )

                            # ================= SAVE BEST =================

                            best_detection = {

                                "message": message,

                                "direction": direction,

                                "guidance": guidance,

                                "confidence": round(
                                    confidence,
                                    3
                                ),

                                "distance_pixels": round(
                                    distance_px,
                                    1
                                ),

                                "distance_meters": round(
                                    distance_m,
                                    2
                                ),

                                "detected_name": detected_name,
                            }

                            best_confidence = confidence

                        except Exception as box_error:

                            print(
                                f"BOX ERROR: {box_error}"
                            )

                # ================= RESPONSE =================

                if best_detection:

                    print(
                        f"FOUND: {best_detection}"
                    )

                    await self.send_json({

                        "module": "specific_object",

                        "status": "found",

                        "object_detection":
                            best_detection
                    })

                else:

                    print(
                        f"{object_name} NOT FOUND"
                    )

                    await self.send_json({

                        "module": "specific_object",

                        "status": "not_found",

                        "object_message":
                            f"{object_name.capitalize()} not found"
                    })

            # ================= CLEANUP =================

            finally:

                try:

                    if (
                            resized_path and
                            os.path.exists(resized_path)
                    ):
                        os.remove(resized_path)

                    if (
                            tmp_path and
                            os.path.exists(tmp_path)
                    ):
                        os.remove(tmp_path)

                except Exception as cleanup_error:

                    print(
                        f"CLEANUP ERROR: {cleanup_error}"
                    )

        # ================= GLOBAL ERROR =================

        except Exception as e:

            print(f"SERVER ERROR: {e}")

            await self.send_json({

                "error":
                    f"server_error: {str(e)}"
            })

    # ================= SEND JSON =================

    async def send_json(self, data):

        await self.send(
            text_data=json.dumps(data)
        )