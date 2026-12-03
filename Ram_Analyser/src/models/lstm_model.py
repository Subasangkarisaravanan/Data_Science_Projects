"""Chronological next-category prediction without crossing session boundaries."""
import os
import json
import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score, f1_score
from sklearn.utils.class_weight import compute_class_weight
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Embedding, LSTM, Dense, Dropout
from tensorflow.keras.callbacks import EarlyStopping
from src.config.paths import SESSION_HISTORY, PROCESSED_DIR

SEQ_LEN = 5
MIN_SEQUENCES = 40
MODEL_PATH = os.path.join(PROCESSED_DIR, "lstm_model.keras")
ENCODER_PATH = os.path.join(PROCESSED_DIR, "lstm_categories.json")


def main():
    print("\n========== SESSION-AWARE LSTM ==========\n")
    if not os.path.exists(SESSION_HISTORY):
        raise FileNotFoundError(SESSION_HISTORY)
    df = pd.read_csv(SESSION_HISTORY)
    needed = {"timestamp", "category"}
    if not needed.issubset(df.columns):
        raise ValueError(f"Missing columns: {sorted(needed - set(df.columns))}")
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df = df.dropna(subset=["timestamp", "category"]).copy()
    session_col = "session_key" if "session_key" in df else "session_id"
    if session_col not in df:
        raise ValueError("No session identifier available; run session_builder first.")
    df["category"] = df["category"].astype(str).str.strip()
    encoder = LabelEncoder()
    df["encoded"] = encoder.fit_transform(df["category"])

    X, y, times = [], [], []
    for _, group in df.sort_values("timestamp").groupby(session_col, sort=False):
        seq = group["encoded"].to_numpy()
        ts = group["timestamp"].to_numpy()
        for i in range(SEQ_LEN, len(seq)):
            X.append(seq[i-SEQ_LEN:i])
            y.append(seq[i])
            times.append(ts[i])
    if len(X) < MIN_SEQUENCES:
        print(f"Only {len(X)} sequences available; need at least {MIN_SEQUENCES}.")
        print("Collect more browsing sessions before training a deep-learning model.")
        return

    X, y = np.asarray(X, dtype=np.int32), np.asarray(y, dtype=np.int32)
    order = np.argsort(np.asarray(times))
    X, y = X[order], y[order]
    split = max(1, int(len(X) * 0.8))
    if split >= len(X):
        print("Not enough held-out sequences for evaluation.")
        return
    X_train, X_test = X[:split], X[split:]
    y_train, y_test = y[:split], y[split:]
    present = np.unique(y_train)
    weights = compute_class_weight(class_weight="balanced", classes=present, y=y_train)
    class_weights = {int(cls): float(min(w, 8.0)) for cls, w in zip(present, weights)}

    model = Sequential([
        Embedding(input_dim=len(encoder.classes_), output_dim=24, input_length=SEQ_LEN),
        LSTM(48, dropout=0.2, recurrent_dropout=0.0),
        Dense(32, activation="relu"),
        Dropout(0.2),
        Dense(len(encoder.classes_), activation="softmax"),
    ])
    model.compile(optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    early = EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True)
    model.fit(
        X_train, y_train, validation_split=0.2, epochs=40, batch_size=32,
        class_weight=class_weights, callbacks=[early], verbose=1, shuffle=False
    )
    probabilities = model.predict(X_test, verbose=0)
    pred = probabilities.argmax(axis=1)
    labels = np.arange(len(encoder.classes_))
    print(f"\nTest accuracy: {accuracy_score(y_test, pred):.4f}")
    print(f"Macro F1: {f1_score(y_test, pred, average='macro', zero_division=0):.4f}")
    print(classification_report(
        y_test, pred, labels=labels, target_names=encoder.classes_, zero_division=0
    ))
    os.makedirs(PROCESSED_DIR, exist_ok=True)
    model.save(MODEL_PATH)
    with open(ENCODER_PATH, "w", encoding="utf-8") as f:
        json.dump(encoder.classes_.tolist(), f, ensure_ascii=False, indent=2)
    print(f"Model saved: {MODEL_PATH}")
    print(f"Category mapping saved: {ENCODER_PATH}")


if __name__ == "__main__":
    main()
