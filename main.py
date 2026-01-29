import os
import cv2
import time
import threading
import pyttsx3
from ultralytics import YOLO
from plyer import notification
import requests

# ================= SETTINGS =================
MODEL_PATH = "yolov8n.pt"
CONF_THRESHOLD = 0.6
SKIP_FRAMES = 2
SAVE_DIR = "intruders"
ALERT_SOUND = "alarm.mp3"

# REPLACE THESE WITH YOUR REAL VALUES
TELEGRAM_BOT_TOKEN = "8027470036:AAHeAs1ukAmISQrUQZirawK65wxSxMnUOuQ"
TELEGRAM_CHAT_ID = "1656335538"

# Alert control
ALERT_COOLDOWN = 10  # seconds
LAST_ALERT_TIME = 0

# ================= SETUP =================
os.makedirs(SAVE_DIR, exist_ok=True)

model = YOLO(MODEL_PATH)

cap = cv2.VideoCapture(0)
window = "Intruder Detection System"
cv2.namedWindow(window, cv2.WINDOW_NORMAL)
cv2.setWindowProperty(window, cv2.WND_PROP_FULLSCREEN, cv2.WINDOW_FULLSCREEN)

frame_count = 0

# ================= ALERT FUNCTION =================
def alert_and_save(frame):
    try:
        timestamp = time.strftime("%Y-%m-%d_%H-%M-%S")
        filename = os.path.join(SAVE_DIR, f"intruder_{timestamp}.jpg")
        cv2.imwrite(filename, frame)

        #Alarm sound (Windows safe)
        if os.path.exists(ALERT_SOUND):
            threading.Thread(
                target=lambda: os.system(f'start "" "{ALERT_SOUND}"'),
                daemon=True
            ).start()

        # Voice alert
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.say("Intruder detected!")
            engine.runAndWait()
            engine.stop()
        except:
            pass

        # Desktop notification
        try:
            notification.notify(
                title="🚨 Intruder Alert!",
                message="Person detected by camera",
                timeout=5
            )
        except:
            pass

        # Telegram photo + caption (FIXED)
        if TELEGRAM_BOT_TOKEN != "YOUR_BOT_TOKEN":
            with open(filename, 'rb') as photo:
                files = {'photo': photo}
                data = {
                    "chat_id": TELEGRAM_CHAT_ID,
                    "caption": f"🚨 INTRUDER ALERT!\n🕒 Time: {timestamp}"
                }
                requests.post(
                    f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendPhoto",
                    files=files,
                    data=data
                )

    except Exception as e:
        print("Alert error:", e)

# ================= MAIN LOOP =================
while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame_count += 1

    if frame_count % (SKIP_FRAMES + 1) == 0:
        results = model(frame, conf=CONF_THRESHOLD, verbose=False)

        for r in results:
            for box in r.boxes:
                cls = int(box.cls[0])
                label = model.names[cls]
                conf = float(box.conf[0])

                if label == "person":
                    x1, y1, x2, y2 = map(int, box.xyxy[0])

                    cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 2)
                    cv2.putText(
                        frame,
                        f"INTRUDER {conf:.2f}",
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 0, 255),
                        2
                    )

                    current_time = time.time()
                    if current_time - LAST_ALERT_TIME > ALERT_COOLDOWN:
                        LAST_ALERT_TIME = current_time
                        threading.Thread(
                            target=alert_and_save,
                            args=(frame.copy(),),
                            daemon=True
                        ).start()

    cv2.imshow(window, frame)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()
