# 🤟 Real-Time Sign Language Recognition System

A complete end-to-end Machine Learning pipeline and Web Dashboard to recognize American Sign Language (ASL) gestures in real-time using your webcam.

Built with **MediaPipe**, **Scikit-Learn (RandomForest)**, and **FastAPI**.

## 🚀 Quick Setup (Windows)

1. Double-click the `install_slr.bat` script. This will create a local Python environment and install all dependencies.
2. Activate the environment in your terminal:
   ```cmd
   call slr_env\Scripts\activate.bat
   ```

*(Alternatively, run `pip install -r requirements.txt` manually).*

---

## 🛠️ Step 1: Collect Data

To train your AI, you need to show it how you sign the letters A-Z.

```cmd
python collect_data.py
```
1. A webcam window will open.
2. Press a letter key (e.g., `A`) to set the label.
3. Make the sign for `A` with your hand.
4. Press `SPACE` to start recording frames. Move your hand slightly to capture different angles.
5. Press `SPACE` again to pause.
6. Repeat for all letters (we recommend at least 50-100 samples per letter).
7. Press `Q` to save and quit. Data is saved in `data/gesture_data.csv`.

*(Pro-tip: You can also record dynamic gestures like `SPACE` or `DEL` to control the text buffer!)*

---

## 🧠 Step 2: Train the ML Model

Once you have your data collected, let's teach the AI.

```cmd
python train_model.py
```
This loads your CSV dataset, splits it into training/testing sets, and trains a Random Forest Classifier. It will print out the accuracy metric (aim for > 90%!).

The trained models will be saved in `models/sign_model.pkl`.

---

## 📷 Step 3: Run the Recognizer

### Option A: Standalone Real-Time Window
```cmd
python recognize.py
```
This will open a lightweight OpenCV window that draws the hand skeleton, predicts the gesture live, and builds words and sentences.

### Option B: The Beautiful Web Dashboard 🔥
1. Start the backend WebSocket server:
   ```cmd
   python slr_server.py
   ```
2. Open the frontend dashboard:
   Open `slr_dashboard/index.html` directly in your browser or run a simple server:
   ```cmd
   cd slr_dashboard
   python -m http.server 3001
   ```
   Then navigate to `http://localhost:3001` in your browser.

The dashboard features a live holographic video feed, confidence bars, and real-time sentence aggregation!

---

## 🔧 Troubleshooting
- **No webcam detected?** Ensure no other applications (like Zoom/Teams) are using your camera.
- **Model not accurate?** Usually means you need more varied data in `collect_data.py`. Try capturing gestures at different distances and slight angles. Background doesn't matter since MediaPipe tracks the hand skeleton directly.
