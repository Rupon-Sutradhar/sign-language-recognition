import cv2
import mediapipe as mp
import numpy as np
import joblib
import os
import asyncio
import base64
import threading
import time
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

# ─── App Setup ────────────────────────────────────────────────────────────────
app = FastAPI(title="Sign Language Recognition Server")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Paths ────────────────────────────────────────────────────────────────────
MODEL_DIR          = "models"
MODEL_FILE         = os.path.join(MODEL_DIR, "sign_model.pkl")
LABEL_ENCODER_FILE = os.path.join(MODEL_DIR, "label_encoder.pkl")

# ─── Global State ─────────────────────────────────────────────────────────────
model            = None
le               = None
is_model_loaded  = False
active_connections: set = set()
latest_frame_data: dict = {}

# Shared word / sentence state (thread-safe via a lock)
state_lock = threading.Lock()
shared_state = {
    "word": "",
    "sentence": "",
    "last_pred": None,
    "consistent_frames": 0,
    "post_add_lockout": 0,   # frames to ignore after a letter is added
}
# Number of consecutive frames needed to confirm a letter (~0.5 sec at 15fps)
COOLDOWN_FRAMES   = 8
# After typing a letter, ignore that same sign for N frames (prevents double-add)
POST_ADD_LOCKOUT  = 10

def load_model():
    global model, le, is_model_loaded
    if os.path.exists(MODEL_FILE) and os.path.exists(LABEL_ENCODER_FILE):
        model = joblib.load(MODEL_FILE)
        le    = joblib.load(LABEL_ENCODER_FILE)
        is_model_loaded = True
        print("[SLR] Model loaded successfully.")
    else:
        print("[SLR] WARNING: Model files not found. Run train_model.py first.")

def get_landmark_features(hand_landmarks):
    base_x = hand_landmarks.landmark[0].x
    base_y = hand_landmarks.landmark[0].y
    base_z = hand_landmarks.landmark[0].z
    features = []
    for lm in hand_landmarks.landmark:
        features.extend([lm.x - base_x, lm.y - base_y, lm.z - base_z])
    return features

# ─── Video Processing Thread ──────────────────────────────────────────────────
def video_processing_thread():
    global latest_frame_data

    mp_hands        = mp.solutions.hands
    mp_drawing      = mp.solutions.drawing_utils
    mp_drawing_styles = mp.solutions.drawing_styles

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[SLR] ERROR: Cannot open webcam!")
        return

    print("[SLR] Webcam started. Streaming to dashboard...")

    while True:
        success, image = cap.read()
        if not success:
            time.sleep(0.05)
            continue

        image     = cv2.flip(image, 1)
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results   = hands.process(image_rgb)

        predicted_char = ""
        confidence     = 0.0

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    image,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style()
                )

                if is_model_loaded:
                    features      = get_landmark_features(hand_landmarks)
                    features_np   = np.array(features).reshape(1, -1)
                    pred          = model.predict(features_np)
                    prob          = model.predict_proba(features_np)[0]
                    confidence    = float(np.max(prob))

                    if confidence > 0.6:
                        predicted_char = le.inverse_transform(pred)[0]

                        with state_lock:
                            s = shared_state

                            # Burn down post-add lockout first
                            if s["post_add_lockout"] > 0:
                                s["post_add_lockout"] -= 1
                            elif predicted_char == s["last_pred"]:
                                s["consistent_frames"] += 1
                                # Use >= so a skipped frame never prevents firing
                                if s["consistent_frames"] >= COOLDOWN_FRAMES:
                                    if predicted_char == 'SPACE':
                                        s["word"] += " "
                                    elif predicted_char == 'DEL':
                                        s["word"] = s["word"][:-1]
                                    else:
                                        s["word"] += predicted_char
                                    # Reset so the user must break & re-sign to type again
                                    s["consistent_frames"] = 0
                                    s["last_pred"]         = None
                                    s["post_add_lockout"]  = POST_ADD_LOCKOUT
                            else:
                                s["consistent_frames"] = 0
                                s["last_pred"] = predicted_char

        # Resize for bandwidth efficiency
        frame_small = cv2.resize(image, (640, 480))
        _, buf      = cv2.imencode('.jpg', frame_small, [cv2.IMWRITE_JPEG_QUALITY, 75])
        b64_img     = base64.b64encode(buf).decode('utf-8')

        with state_lock:
            progress = min(shared_state["consistent_frames"] / COOLDOWN_FRAMES, 1.0) if predicted_char else 0.0
            word     = shared_state["word"]
            sentence = shared_state["sentence"]

        latest_frame_data = {
            "image":      f"data:image/jpeg;base64,{b64_img}",
            "prediction": predicted_char,
            "confidence": confidence,
            "word":       word,
            "sentence":   sentence,
            "progress":   progress,
        }

        time.sleep(1 / 15)  # ~15 FPS

    cap.release()

# ─── Startup ──────────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    load_model()
    t = threading.Thread(target=video_processing_thread, daemon=True)
    t.start()

# ─── REST Endpoints ───────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {"app": "Sign Language Recognition Server", "status": "running"}

@app.get("/slr/status")
def get_status():
    return {
        "model_loaded":  is_model_loaded,
        "connections":   len(active_connections),
        "current_word":  shared_state.get("word", ""),
        "current_sentence": shared_state.get("sentence", ""),
    }

# ─── WebSocket Endpoint ───────────────────────────────────────────────────────
@app.websocket("/slr/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_connections.add(websocket)
    print(f"[SLR] Client connected. Total: {len(active_connections)}")
    try:
        while True:
            if latest_frame_data:
                await websocket.send_json(latest_frame_data)

            # Non-blocking check for incoming commands from the browser
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=0.01)
                with state_lock:
                    if data == "CLEAR":
                        shared_state["word"]     = ""
                        shared_state["sentence"] = ""
                    elif data == "SPACE":
                        if shared_state["word"]:
                            shared_state["sentence"] += shared_state["word"] + " "
                            shared_state["word"] = ""
            except asyncio.TimeoutError:
                pass

            await asyncio.sleep(1 / 15)

    except WebSocketDisconnect:
        active_connections.discard(websocket)
        print(f"[SLR] Client disconnected. Total: {len(active_connections)}")
    except Exception as e:
        active_connections.discard(websocket)
        print(f"[SLR] Connection error: {e}")

# ─── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("="*50)
    print("  Sign Language Recognition Server")
    print("  http://localhost:8001")
    print("  WebSocket: ws://localhost:8001/slr/ws")
    print("="*50)
    uvicorn.run("slr_server:app", host="0.0.0.0", port=8001, reload=False)
