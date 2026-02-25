import cv2
import numpy as np
import time
import requests
import threading
import mediapipe as mp
from mediapipe.tasks.python import vision
from mediapipe.tasks import python

SERVER_URL = "http://127.0.0.1:5000/api/tasks"

class GestureDetector:
    def __init__(self, model_path="hand_landmarker.task"):
        BaseOptions = python.BaseOptions
        HandLandmarker = vision.HandLandmarker
        HandLandmarkerOptions = vision.HandLandmarkerOptions
        VisionRunningMode = vision.RunningMode

        # Initialize hand landmarker
        self.landmarker = HandLandmarker.create_from_options(
            HandLandmarkerOptions(
                base_options=BaseOptions(model_asset_path=model_path),
                running_mode=VisionRunningMode.LIVE_STREAM,
                num_hands=1,
                result_callback=self._callback
            )
        )

        # ✅ Increased cooldown to 2 seconds to prevent rapid triggers
        self.cooldown = 2.0
        self.last_trigger = time.time()
        self.frame_width = 640
        self.frame_height = 480
        self.latest_frame = None
        self.latest_landmarks = []

    # Detect gestures based on finger positions
    def detect_gesture(self, landmarks):
        tips = [4, 8, 12, 16, 20]
        fingers = []
        for i, tip_id in enumerate(tips):
            tip = landmarks[tip_id]
            pip = landmarks[tip_id - 2]
            if i == 0:  # Thumb horizontal check
                fingers.append(tip[0] > pip[0])
            else:
                fingers.append(tip[1] < pip[1])
        if all(fingers):
            return "FOCUS"
        elif fingers[0] and not any(fingers[1:]):
            return "ATTENTION"
        elif not any(fingers):
            return "QUICK"
        return None

    # Trigger task creation via POST request
    def trigger_action(self, gesture):
        if time.time() - self.last_trigger < self.cooldown:
            return
        self.last_trigger = time.time()
        timestamp = time.strftime("%H:%M:%S")
        print(f"Gesture Detected: {gesture} at {timestamp}")

        def send_request():
            try:
                title = f"{gesture} Gesture Task"
                description = f"Created via {gesture} gesture at {timestamp}"
                res = requests.post(SERVER_URL, json={"title": title, "description": description})
                print(f"POST {gesture}: status={res.status_code}, response={res.text}")
            except Exception as e:
                print("Server not reachable:", e)

        threading.Thread(target=send_request, daemon=True).start()

    # Mediapipe callback for each frame
    def _callback(self, result, output_image, timestamp_ms):
        if not result.hand_landmarks:
            self.latest_landmarks = []
            return
        self.latest_landmarks = result.hand_landmarks
        for hand in result.hand_landmarks:
            pts = np.array([[lm.x, lm.y, lm.z] for lm in hand])
            gesture = self.detect_gesture(pts)
            if gesture:
                self.trigger_action(gesture)
        self.latest_frame = output_image.numpy_view()

    # Run camera
    def run(self):
        cap = cv2.VideoCapture(0)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.frame_height)

        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                continue
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            timestamp_ms = int(time.time() * 1000)
            self.landmarker.detect_async(mp_image, timestamp_ms)

            # Visualization
            if self.latest_frame is not None:
                vis_frame = self.latest_frame.copy()
                for hand in self.latest_landmarks:
                    for lm in hand:
                        x_px = int(lm.x * vis_frame.shape[1])
                        y_px = int(lm.y * vis_frame.shape[0])
                        cv2.circle(vis_frame, (x_px, y_px), 3, (0, 255, 0), -1)
                cv2.imshow("Hand Gesture", vis_frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break

        cap.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    detector = GestureDetector()
    detector.run()