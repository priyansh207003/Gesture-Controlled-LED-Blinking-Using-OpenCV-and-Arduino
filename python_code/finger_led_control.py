import cv2
import mediapipe as mp
import serial
import time
import sys
from collections import deque

# ====== SETTINGS ======
ARDUINO_PORT = 'COM5'  # Change to your Arduino port
BAUD_RATE = 9600
CAMERA_INDEX = 0       # 0 for default camera, 1 or 2 for external
SMOOTHING_WINDOW = 5   # Number of frames to average for finger count

# ====== CONNECT TO ARDUINO ======
try:
    arduino = serial.Serial(ARDUINO_PORT, BAUD_RATE, timeout=1)
    time.sleep(2)  # wait for connection
    print(f"[INFO] Connected to Arduino on {ARDUINO_PORT}")
except serial.SerialException:
    print(f"[ERROR] Could not connect to Arduino on {ARDUINO_PORT}")
    sys.exit()

# ====== CAMERA SETUP ======
cap = cv2.VideoCapture(CAMERA_INDEX)
if not cap.isOpened():
    print(f"[ERROR] Cannot access camera at index {CAMERA_INDEX}")
    sys.exit()

print("[INFO] Camera started. Press 'q' to quit.")

# ====== MEDIAPIPE SETUP ======
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# ====== HELPER FUNCTION ======
def count_fingers(lm):
    fingers = 0

    # Thumb: check horizontal movement for right hand
    if lm[4].x > lm[3].x:  # Adjust if left hand is dominant
        fingers += 1

    # Other fingers: check vertical movement
    tip_ids = [8, 12, 16, 20]
    for tip in tip_ids:
        if lm[tip].y < lm[tip - 2].y:
            fingers += 1

    return fingers

# ====== Smoothing ======
finger_history = deque(maxlen=SMOOTHING_WINDOW)

# ====== MAIN LOOP ======
while True:
    ret, frame = cap.read()
    if not ret:
        print("[WARNING] Frame capture failed.")
        break

    frame = cv2.flip(frame, 1)  # mirror image
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb_frame)

    finger_count = 0

    if result.multi_hand_landmarks:
        for hand_landmarks in result.multi_hand_landmarks:
            lm = hand_landmarks.landmark
            finger_count = count_fingers(lm)
            mp_draw.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

    # Smooth finger count
    finger_history.append(finger_count)
    smooth_count = round(sum(finger_history) / len(finger_history))

    # Send finger count to Arduino
    try:
        arduino.write(str(smooth_count).encode())
    except serial.SerialException:
        print("[ERROR] Lost connection to Arduino.")
        break

    # Display
    cv2.putText(frame, f'Fingers: {smooth_count}', (50, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.imshow('Finger Counter', frame)

    # Exit condition
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ====== CLEANUP ======
cap.release()
arduino.close()
cv2.destroyAllWindows()
print("[INFO] Program ended.")
