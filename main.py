import cv2
from ultralytics import YOLO
import winsound
import os
import csv
from datetime import datetime

# Setup
os.makedirs("screenshots", exist_ok=True)
os.makedirs("logs", exist_ok=True)
log_file = "logs/alerts.csv"

# Initialize CSV
if not os.path.exists(log_file):
    with open(log_file, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Date", "Time", "Status", "Details"])

# Load YOLO model
model = YOLO("yolov8n.pt")
camera = cv2.VideoCapture(0)

# Restricted Area Coordinates
rx1, ry1, rx2, ry2 = 10, 10, 500, 400

alarm_playing = False
screenshot_cooldown = 0
was_present = False  # Track the previous state

def log_event(status, details):
    with open(log_file, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%H:%M:%S"), status, details])

while True:
    success, frame = camera.read()
    if not success: break

    results = model(frame, verbose=False)
    intruder_detected = False

    # Draw Restricted Area
    cv2.rectangle(frame, (rx1, ry1), (rx2, ry2), (0, 0, 255), 2)
    cv2.putText(frame, "Restricted Area", (rx1, ry1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

    for result in results:
        for box in result.boxes:
            if int(box.cls[0]) == 0:  # Person
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
                
                if rx1 < cx < rx2 and ry1 < cy < ry2:
                    intruder_detected = True
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                else:
                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

    # --- Present/Absent Logic ---
    if intruder_detected and not was_present:
        # Event: Person just arrived
        print("Status: Present")
        log_event("Present", "Intruder entered restricted area")
        was_present = True
        
        # Start Alarm
        winsound.PlaySound("alarm.wav", winsound.SND_FILENAME | winsound.SND_ASYNC)
        alarm_playing = True

    elif not intruder_detected and was_present:
        # Event: Person just left
        print("Status: Absent")
        log_event("Absent", "Intruder left restricted area")
        was_present = False
        
        # Stop Alarm
        winsound.PlaySound(None, 0)
        alarm_playing = False

    # --- Visual Overlays ---
    current_time = datetime.now().strftime("%H:%M:%S")
    status_text = "PRESENT" if intruder_detected else "ABSENT"
    status_color = (0, 0, 255) if intruder_detected else (0, 255, 0)
    
    cv2.putText(frame, f"Status: {status_text}", (50, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, status_color, 2)
    cv2.putText(frame, f"Time: {current_time}", (50, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

    # Save screenshot during presence
    if intruder_detected and screenshot_cooldown == 0:
        filename = datetime.now().strftime("screenshots/%Y%m%d_%H%M%S.jpg")
        cv2.imwrite(filename, frame)
        screenshot_cooldown = 100 

    if screenshot_cooldown > 0: screenshot_cooldown -= 1

    cv2.imshow("Hostel Security Monitoring", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"): break

camera.release()
cv2.destroyAllWindows()