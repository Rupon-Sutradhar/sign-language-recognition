import cv2
import mediapipe as mp
import numpy as np
import os

# ─── MediaPipe Setup ────────────────────────────────────────────────────────
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.5
)

# ─── Constants ───────────────────────────────────────────────────────────────
DATA_FILE = "data/gesture_data.csv"
TARGET_SAMPLES = 150  # Samples per letter to aim for
LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")

# ─── Color Palette ───────────────────────────────────────────────────────────
BG_DARK       = (30, 30, 30)
CYAN          = (255, 220, 0)
GREEN         = (80, 220, 80)
RED           = (80, 80, 220)
WHITE         = (255, 255, 255)
GRAY          = (150, 150, 150)
PANEL_BG      = (20, 20, 20)
ACCENT        = (200, 100, 255)

def init_csv():
    if not os.path.exists("data"):
        os.makedirs("data")
    if not os.path.exists(DATA_FILE):
        cols = ["label"] + [f"lm_{i}_{axis}" for i in range(21) for axis in ['x', 'y', 'z']]
        with open(DATA_FILE, 'w') as f:
            f.write(','.join(cols) + '\n')
        print(f"Created new data file: {DATA_FILE}")

def get_landmark_features(hand_landmarks):
    """Normalize landmarks relative to wrist (landmark 0)."""
    base_x = hand_landmarks.landmark[0].x
    base_y = hand_landmarks.landmark[0].y
    base_z = hand_landmarks.landmark[0].z
    features = []
    for lm in hand_landmarks.landmark:
        features.extend([lm.x - base_x, lm.y - base_y, lm.z - base_z])
    return features

def count_samples(label):
    """Count how many samples we have for a label."""
    if not os.path.exists(DATA_FILE):
        return 0
    count = 0
    try:
        with open(DATA_FILE, 'r') as f:
            next(f)  # skip header
            for line in f:
                if line.split(',')[0].strip() == label:
                    count += 1
    except Exception:
        pass
    return count

def draw_rounded_rect(img, pt1, pt2, color, thickness=-1, radius=10):
    """Draw a rounded rectangle."""
    x1, y1 = pt1
    x2, y2 = pt2
    if thickness == -1:
        cv2.rectangle(img, (x1 + radius, y1), (x2 - radius, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + radius), (x2, y2 - radius), color, -1)
        cv2.circle(img, (x1 + radius, y1 + radius), radius, color, -1)
        cv2.circle(img, (x2 - radius, y1 + radius), radius, color, -1)
        cv2.circle(img, (x1 + radius, y2 - radius), radius, color, -1)
        cv2.circle(img, (x2 - radius, y2 - radius), radius, color, -1)
    else:
        cv2.rectangle(img, pt1, pt2, color, thickness)

def main():
    init_csv()

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Cannot open webcam!")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    current_letter_idx = 0
    current_label = LETTERS[current_letter_idx]
    recording = False
    sample_count = count_samples(current_label)
    frame_count = 0
    hand_detected = False

    print("\n" + "="*50)
    print("  SIGN LANGUAGE DATA COLLECTION TOOL")
    print("="*50)
    print("  HOW TO USE:")
    print("  1. CLICK on the camera window to focus it")
    print("  2. Press A-Z to select a letter")
    print("  3. Make that sign with your hand")
    print("  4. Press SPACE to start/stop recording")
    print("  5. Press Q to quit and save")
    print("="*50 + "\n")

    while cap.isOpened():
        success, frame = cap.read()
        if not success:
            continue

        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        # ── Process hand landmarks ─────────────────────────────────────
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = hands.process(rgb)
        hand_detected = results.multi_hand_landmarks is not None

        if results.multi_hand_landmarks:
            for hl in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    frame, hl,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style()
                )
                if recording:
                    features = get_landmark_features(hl)
                    row = [current_label] + features
                    with open(DATA_FILE, 'a') as f:
                        f.write(','.join(map(str, row)) + '\n')
                    sample_count += 1

        # ── Left UI Panel ──────────────────────────────────────────────
        panel_w = 280
        panel = np.full((h, panel_w, 3), 18, dtype=np.uint8)

        # Title
        cv2.putText(panel, "DATA COLLECTOR", (15, 35),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, CYAN, 2)
        cv2.line(panel, (15, 45), (panel_w - 15, 45), (60, 60, 60), 1)

        # Big current letter display
        cv2.putText(panel, "CURRENT LABEL", (15, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, GRAY, 1)
        draw_rounded_rect(panel, (15, 90), (265, 210), (40, 40, 40))
        cv2.putText(panel, current_label, (90, 185),
                    cv2.FONT_HERSHEY_SIMPLEX, 4.5, WHITE, 6)

        # Recording status
        status_color = GREEN if recording else RED
        status_text  = "REC  ON" if recording else "REC OFF"
        draw_rounded_rect(panel, (15, 220), (265, 260), (35, 35, 35))
        dot_color = (0, 255, 0) if recording else (0, 0, 255)
        cv2.circle(panel, (35, 240), 8, dot_color, -1)
        if recording:
            cv2.circle(panel, (35, 240), 8, dot_color, 2)
        cv2.putText(panel, status_text, (55, 248),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, status_color, 2)

        # Hand detected indicator
        hd_color = (0, 220, 0) if hand_detected else (0, 0, 220)
        hd_text  = "Hand: DETECTED" if hand_detected else "Hand: NOT FOUND"
        cv2.putText(panel, hd_text, (15, 290),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, hd_color, 1)

        # Progress bar
        cv2.putText(panel, f"Samples: {sample_count} / {TARGET_SAMPLES}", (15, 325),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, GRAY, 1)
        bar_x1, bar_y1, bar_x2, bar_y2 = 15, 332, 265, 348
        cv2.rectangle(panel, (bar_x1, bar_y1), (bar_x2, bar_y2), (50, 50, 50), -1)
        progress = min(sample_count / TARGET_SAMPLES, 1.0)
        fill_x = int(bar_x1 + progress * (bar_x2 - bar_x1))
        bar_color = (80, 220, 80) if progress >= 1.0 else (200, 150, 50)
        if fill_x > bar_x1:
            cv2.rectangle(panel, (bar_x1, bar_y1), (fill_x, bar_y2), bar_color, -1)
        if progress >= 1.0:
            cv2.putText(panel, "TARGET REACHED!", (50, 365),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (80, 220, 80), 1)

        # Letter grid — show all letters + completion dots
        cv2.putText(panel, "PROGRESS", (15, 395),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, GRAY, 1)
        for i, letter in enumerate(LETTERS):
            row = i // 7
            col = i % 7
            lx = 18 + col * 37
            ly = 408 + row * 35
            cnt = count_samples(letter) if frame_count % 30 == 0 or i == current_letter_idx else None
            is_current = (letter == current_label)
            bg = (80, 40, 120) if is_current else (40, 40, 40)
            draw_rounded_rect(panel, (lx, ly), (lx + 30, ly + 25), bg, radius=5)
            txt_color = CYAN if is_current else WHITE
            cv2.putText(panel, letter, (lx + 6, ly + 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, txt_color, 1 if not is_current else 2)

        # Controls hint
        cv2.line(panel, (15, h - 100), (panel_w - 15, h - 100), (50, 50, 50), 1)
        hints = ["A-Z : Select letter", "SPACE: Toggle REC",
                 "->  : Next letter", "<-  : Prev letter", "Q   : Quit & save"]
        for i, hint in enumerate(hints):
            cv2.putText(panel, hint, (18, h - 88 + i * 18),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, GRAY, 1)

        # ── Combine panel + frame ──────────────────────────────────────
        output = np.hstack([panel, frame])

        # Top banner on camera frame
        banner_text = "CLICK THIS WINDOW, then press keys!" if not hand_detected else f"Recording '{current_label}' — press SPACE to {'STOP' if recording else 'START'}"
        cv2.rectangle(output, (panel_w, 0), (output.shape[1], 40), (25, 25, 25), -1)
        cv2.putText(output, banner_text, (panel_w + 15, 27),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, CYAN if not hand_detected else GREEN, 2)

        frame_count += 1
        cv2.imshow("Sign Language Data Collector", output)

        # ── Key handling ───────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF

        if key in (ord('q'), ord('Q'), 27):
            break
        elif key == ord(' '):
            recording = not recording
            if recording:
                print(f"  Recording '{current_label}'...")
            else:
                print(f"  Paused. Total for '{current_label}': {sample_count}")
        elif key == 83 or key == ord('>') or key == ord('.'):   # Right arrow or >
            recording = False
            current_letter_idx = (current_letter_idx + 1) % len(LETTERS)
            current_label = LETTERS[current_letter_idx]
            sample_count = count_samples(current_label)
            print(f"  Switched to: {current_label} (existing samples: {sample_count})")
        elif key == 81 or key == ord('<') or key == ord(','):   # Left arrow or <
            recording = False
            current_letter_idx = (current_letter_idx - 1) % len(LETTERS)
            current_label = LETTERS[current_letter_idx]
            sample_count = count_samples(current_label)
            print(f"  Switched to: {current_label} (existing samples: {sample_count})")
        elif ord('a') <= key <= ord('z'):
            recording = False
            current_label = chr(key).upper()
            current_letter_idx = LETTERS.index(current_label)
            sample_count = count_samples(current_label)
            print(f"  Switched to: {current_label} (existing samples: {sample_count})")
        elif ord('A') <= key <= ord('Z'):
            recording = False
            current_label = chr(key)
            current_letter_idx = LETTERS.index(current_label)
            sample_count = count_samples(current_label)
            print(f"  Switched to: {current_label} (existing samples: {sample_count})")

    cap.release()
    cv2.destroyAllWindows()
    print("\nSaved! Data is in:", DATA_FILE)
    print("Now run: python train_model.py")

if __name__ == "__main__":
    main()
