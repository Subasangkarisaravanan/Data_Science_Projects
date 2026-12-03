import pandas as pd
import numpy as np
import os

from sklearn.preprocessing import StandardScaler

from tensorflow.keras.models import Model
from tensorflow.keras.layers import Input, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping

from src.config.paths import DATA_DIR

print("\n================================================")
print("STEP 7 : ANOMALY DETECTION (FINAL IMPROVED)")
print("================================================\n")

# ------------------------------------------------
# PATHS
# ------------------------------------------------

input_file = os.path.join(DATA_DIR, "processed", "session_features.csv")
output_file = os.path.join(DATA_DIR, "processed", "session_anomalies.csv")

print("📥 Input:", input_file)
print("📤 Output:", output_file)

# ------------------------------------------------
# LOAD DATA
# ------------------------------------------------

if not os.path.exists(input_file):
    print("❌ File not found:", input_file)
    exit()

df = pd.read_csv(input_file)

if df.empty:
    print("⚠️ No data available")
    exit()

print(f"\n📊 Rows loaded: {len(df)}")

# ------------------------------------------------
# FEATURE SELECTION
# ------------------------------------------------

feature_cols = [
    "session_length",
    "pages_visited",
    "unique_domains",
    "domain_switches",
    "session_complexity",
    "ram_per_page",
    "session_intensity"
]

feature_cols = [col for col in feature_cols if col in df.columns]

features = df[feature_cols].fillna(0)

print("\n📋 Features used:", feature_cols)

# ------------------------------------------------
# 🔥 SOFT OUTLIER HANDLING (IMPORTANT)
# ------------------------------------------------

features = features.clip(
    lower=features.quantile(0.01),
    upper=features.quantile(0.99),
    axis=1
)

# ------------------------------------------------
# SCALING
# ------------------------------------------------

scaler = StandardScaler()
X = scaler.fit_transform(features)

# ------------------------------------------------
# 🔥 IMPROVED AUTOENCODER
# ------------------------------------------------

input_dim = X.shape[1]

input_layer = Input(shape=(input_dim,))

# Encoder
x = Dense(64, activation="relu")(input_layer)
x = Dropout(0.2)(x)
x = Dense(32, activation="relu")(x)

# Bottleneck
x = Dense(16, activation="relu")(x)

# Decoder
x = Dense(32, activation="relu")(x)
x = Dropout(0.2)(x)
x = Dense(64, activation="relu")(x)

output_layer = Dense(input_dim, activation="linear")(x)

autoencoder = Model(inputs=input_layer, outputs=output_layer)

autoencoder.compile(
    optimizer=Adam(learning_rate=0.001),
    loss="mse"
)

# ------------------------------------------------
# 🔥 EARLY STOPPING
# ------------------------------------------------

early_stop = EarlyStopping(
    monitor="val_loss",
    patience=5,
    restore_best_weights=True
)

print("\n🤖 Training autoencoder...\n")

history = autoencoder.fit(
    X,
    X,
    epochs=100,
    batch_size=64,
    shuffle=True,
    validation_split=0.2,
    callbacks=[early_stop],
    verbose=1
)

print("✅ Training completed")

# ------------------------------------------------
# RECONSTRUCTION ERROR
# ------------------------------------------------

reconstructions = autoencoder.predict(X, verbose=0)

mse = np.mean(np.power(X - reconstructions, 2), axis=1)

df["anomaly_score"] = mse

# ------------------------------------------------
# 🔥 SMART THRESHOLD (BETTER THAN JUST 95%)
# ------------------------------------------------

p95 = np.percentile(mse, 95)
p99 = np.percentile(mse, 99)

threshold = (p95 + p99) / 2   # balanced threshold

print("\n🚨 Threshold (balanced):", round(threshold, 6))

df["is_anomaly"] = df["anomaly_score"] > threshold

# ------------------------------------------------
# ANALYSIS
# ------------------------------------------------

anomalies = df[df["is_anomaly"]]

print("\n🔥 TOP ANOMALIES:\n")
print(anomalies.sort_values("anomaly_score", ascending=False).head(10))

print("\n📊 ANOMALY SUMMARY:\n")
print(df["is_anomaly"].value_counts())

print("\n📊 Avg anomaly score:", round(df["anomaly_score"].mean(), 6))
print("📊 Max anomaly score:", round(df["anomaly_score"].max(), 6))

# ------------------------------------------------
# SAVE
# ------------------------------------------------

os.makedirs(os.path.dirname(output_file), exist_ok=True)
df.to_csv(output_file, index=False)

print("\n================================================")
print("✅ ANOMALY DATASET SAVED")
print("================================================")

print("📁 Output file:", output_file)
print(f"🚨 Total anomalies detected: {len(anomalies)}")

print("\n================================================")
print("🚀 STEP 7 COMPLETED")
print("================================================")