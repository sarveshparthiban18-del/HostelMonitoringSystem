import cv2
import os
import csv
import winsound
from datetime import datetime
from ultralytics import YOLO

class SecurityBackend:
    def __init__(self):
        # Create directories
        os.makedirs("screenshots", exist_ok=True)
        os.makedirs("logs", exist_ok=True)
        
        self.log_file = "logs/alerts.csv"
        self._init_log_file()
        
        # Load YOLO model
        self.model = YOLO("yolov8n.pt")
        
        # Restricted Area Coordinates
        self.restricted_x1 = 100
        self.restricted_y1 = 100
        self.restricted_x2 = 500
        self.restricted_y2 = 400
        
        # Internal States
        self.alarm_playing = False
        self.screenshot_saved = False

    def _init_log_file(self):
        if not os.path.exists(self.log_file):
            with open(self.log_file, "w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(["Date", "Time", "Persons", "Screenshot"])

    def process_frame(self, frame):
        results = self.model(frame)
        person_count = 0

        # Detect Persons
        for result in results:
            for box in result.boxes:
                cls = int(box.cls[0])
                if cls == 0:  # Person class
                    person_count += 1
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                    cv2.putText(frame, "Person", (x1, y1 - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Draw Restricted Zone Box
        cv2.rectangle(frame, (self.restricted_x1, self.restricted_y1), 
                      (self.restricted_x2, self.restricted_y2), (0, 0, 255), 2)
        cv2.putText(frame, "Restricted Area", (self.restricted_x1, self.restricted_y1 - 10), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

        latest_screenshot = None

        # Alarm & Logging Logic
        if person_count > 0:
            if not self.alarm_playing:
                try:
                    winsound.PlaySound("alarm.wav", winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP)
                except Exception:
                    pass
                self.alarm_playing = True

            if not self.screenshot_saved:
                latest_screenshot = datetime.now().strftime("screenshots/%Y%m%d_%H%M%S.jpg")
                cv2.imwrite(latest_screenshot, frame)

                with open(self.log_file, "a", newline="") as file:
                    writer = csv.writer(file)
                    writer.writerow([
                        datetime.now().strftime("%Y-%m-%d"),
                        datetime.now().strftime("%H:%M:%S"),
                        person_count,
                        latest_screenshot
                    ])
                self.screenshot_saved = True
        else:
            if self.alarm_playing:
                try:
                    winsound.PlaySound(None, 0)
                except Exception:
                    pass
                self.alarm_playing = False
            self.screenshot_saved = False

        return frame, person_count, self.alarm_playing, latest_screenshot

    def stop_alarm(self):
        try:
            winsound.PlaySound(None, 0)
        except Exception:
            pass
        self.alarm_playing = False