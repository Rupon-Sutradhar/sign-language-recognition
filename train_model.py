import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score
import joblib
import os

DATA_FILE = "data/gesture_data.csv"
MODEL_DIR = "models"
MODEL_FILE = os.path.join(MODEL_DIR, "sign_model.pkl")
LABEL_ENCODER_FILE = os.path.join(MODEL_DIR, "label_encoder.pkl")

def train():
    if not os.path.exists(DATA_FILE):
        print(f"Error: Data file '{DATA_FILE}' not found. Please run collect_data.py first to collect some data.")
        return
        
    print("Loading dataset...")
    df = pd.read_csv(DATA_FILE)
    
    if len(df) == 0:
        print("Error: Dataset is empty. Please collect some gesture data first.")
        return
        
    print(f"Loaded {len(df)} samples across {df['label'].nunique()} classes: {df['label'].unique()}")
    
    # Separate features and labels
    X = df.drop('label', axis=1).values
    y = df['label'].values
    
    # Encode labels (e.g., 'A', 'B' -> 0, 1)
    le = LabelEncoder()
    y_encoded = le.fit_transform(y)
    
    print("\nSplitting dataset into training and testing sets (80/20)...")
    X_train, X_test, y_train, y_test = train_test_split(X, y_encoded, test_size=0.2, random_state=42, stratify=y_encoded)
    
    print("Training RandomForest Classifier...")
    model = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
    model.fit(X_train, y_train)
    
    print("Evaluating model...")
    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    
    print(f"\n====================================")
    print(f"Model Accuracy: {acc * 100:.2f}%")
    print(f"====================================\n")
    print("Classification Report:")
    labels = le.inverse_transform(np.unique(y_encoded))
    print(classification_report(y_test, y_pred, target_names=labels))
    
    print("Saving model and label encoder...")
    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)
        
    joblib.dump(model, MODEL_FILE)
    joblib.dump(le, LABEL_ENCODER_FILE)
    print(f"Successfully saved to {MODEL_DIR}/")

if __name__ == "__main__":
    train()
