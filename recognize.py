import cv2
import mediapipe as mp
import numpy as np
import joblib
import os
import time

mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles

MODEL_DIR = "models"
MODEL_FILE = os.path.join(MODEL_DIR, "sign_model.pkl")
LABEL_ENCODER_FILE = os.path.join(MODEL_DIR, "label_encoder.pkl")

def get_landmark_features(hand_landmarks):
    # Normalize by the wrist position (landmark 0) to make it invariant to position in frame
    base_x = hand_landmarks.landmark[0].x
    base_y = hand_landmarks.landmark[0].y
    base_z = hand_landmarks.landmark[0].z
    
    features = []
    for lm in hand_landmarks.landmark:
        features.extend([lm.x - base_x, lm.y - base_y, lm.z - base_z])
    return features

def main():
    if not os.path.exists(MODEL_FILE) or not os.path.exists(LABEL_ENCODER_FILE):
        print("Error: Model files not found. Please run train_model.py first.")
        return
        
    print("Loading model...")
    model = joblib.load(MODEL_FILE)
    le = joblib.load(LABEL_ENCODER_FILE)
    
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.7,
        min_tracking_confidence=0.5
    )
    
    cap = cv2.VideoCapture(0)
    
    # State for building words/sentences
    current_word = ""
    sentence = ""
    last_pred = None
    consistent_frames = 0
    COOLDOWN_FRAMES = 15 # Frames to wait before appending letter
    
    print("\n=== Real-Time Sign Language Recognizer ===")
    print("Press 'C' to clear the current word/sentence.")
    print("Press 'SPACE' to manually add a space.")
    print("Press 'Q' or 'ESC' to quit.")
    print("==========================================\n")
    
    while cap.isOpened():
        success, image = cap.read()
        if not success:
            continue
            
        image = cv2.flip(image, 1) # Selfie view
        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        results = hands.process(image_rgb)
        
        predicted_char = ""
        confidence = 0.0
        
        # Draw UI overlay background
        cv2.rectangle(image, (0, 0), (image.shape[1], 140), (40, 40, 40), -1)
        
        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                mp_drawing.draw_landmarks(
                    image,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_drawing_styles.get_default_hand_landmarks_style(),
                    mp_drawing_styles.get_default_hand_connections_style())
                
                features = get_landmark_features(hand_landmarks)
                
                # Predict
                features_np = np.array(features).reshape(1, -1)
                pred = model.predict(features_np)
                prob = model.predict_proba(features_np)[0]
                confidence = np.max(prob)
                
                if confidence > 0.6:  # Trust threshold
                    predicted_char = le.inverse_transform(pred)[0]
                    
                    # Word/Sentence building logic
                    if predicted_char == last_pred:
                        consistent_frames += 1
                        
                        # Show progress bar for "typing" the letter
                        progress = min(consistent_frames / COOLDOWN_FRAMES, 1.0)
                        cv2.rectangle(image, (15, 120), (15 + int(100 * progress), 130), (0, 255, 0), -1)
                        cv2.rectangle(image, (15, 120), (115, 130), (255, 255, 255), 1)
                        
                        if consistent_frames == COOLDOWN_FRAMES:
                            if predicted_char == 'SPACE':
                                current_word += " "
                            elif predicted_char == 'DEL':
                                current_word = current_word[:-1]
                            else:
                                current_word += predicted_char
                            # Reset to avoid repeated typing unless they move hand and come back
                            consistent_frames = 0
                    else:
                        consistent_frames = 0
                        last_pred = predicted_char
                            
        # Display Prediction Info
        cv2.putText(image, "Prediction:", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1)
        if predicted_char:
            color = (0, 255, 0) if confidence > 0.8 else (0, 165, 255)
            cv2.putText(image, f"{predicted_char}", (15, 85), cv2.FONT_HERSHEY_SIMPLEX, 2, color, 3)
            cv2.putText(image, f"{confidence*100:.0f}%", (70, 80), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            
        # Display Word and Sentence
        cv2.putText(image, "Word:", (200, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (200, 200, 200), 1)
        cv2.putText(image, f"{current_word}_", (200, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (255, 255, 255), 2)
        
        cv2.putText(image, "Sentence:", (200, 105), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)
        cv2.putText(image, f"{sentence} {current_word}", (200, 130), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 200, 0), 2)
                        
        cv2.imshow('Sign Language Recognizer', image)
        
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == ord('Q') or key == 27:
            break
        elif key == ord('c') or key == ord('C'):
            current_word = ""
            sentence = ""
        elif key == ord(' '):
            if current_word:
                sentence += current_word + " "
                current_word = ""

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
