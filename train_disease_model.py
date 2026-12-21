"""
Plant Leaf Disease Image Classification Training Script (TensorFlow / Keras)

Usage:
1. Install TensorFlow:
   pip install tensorflow==2.18.0
2. Organize your labeled dataset (e.g., PlantVillage) into:
   datasets/plant_disease/
     train/
       Tomato___Early_blight/
       Tomato___Healthy/
       Rice___Leaf_blast/
       ...
     val/
       Tomato___Early_blight/
       Tomato___Healthy/
       ...
3. Run:
   python ml/train_disease_model.py --data_dir datasets/plant_disease --epochs 10

This script saves:
- ml/models/plant_disease_model.keras
- ml/models/disease_labels.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = ROOT_DIR / "ml" / "models"


def train_disease_classifier(data_dir: Path, epochs: int = 10, batch_size: int = 32) -> None:
    try:
        import tensorflow as tf
    except ImportError as exc:
        raise RuntimeError(
            "TensorFlow is not installed. Run `pip install tensorflow` to train the disease model."
        ) from exc

    train_dir = data_dir / "train"
    val_dir = data_dir / "val"
    if not train_dir.exists() or not val_dir.exists():
        raise FileNotFoundError(
            f"Expected 'train' and 'val' subdirectories inside {data_dir}."
        )

    img_size = (224, 224)
    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir, image_size=img_size, batch_size=batch_size, label_mode="categorical"
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir, image_size=img_size, batch_size=batch_size, label_mode="categorical"
    )

    class_names = train_ds.class_names
    AUTOTUNE = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(buffer_size=AUTOTUNE)
    val_ds = val_ds.prefetch(buffer_size=AUTOTUNE)

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3), include_top=False, weights="imagenet"
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=(224, 224, 3))
    x = tf.keras.applications.mobilenet_v2.preprocess_input(inputs)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)
    x = tf.keras.layers.Dropout(0.25)(x)
    outputs = tf.keras.layers.Dense(len(class_names), activation="softmax")(x)

    model = tf.keras.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    model.fit(train_ds, validation_data=val_ds, epochs=epochs)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / "plant_disease_model.keras"
    labels_path = MODELS_DIR / "disease_labels.json"

    model.save(model_path)
    with open(labels_path, "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)

    print(f"Saved trained disease model to {model_path}")
    print(f"Saved class labels ({len(class_names)}) to {labels_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train crop leaf disease classifier")
    parser.add_argument("--data_dir", type=Path, default=ROOT_DIR / "datasets" / "plant_disease")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch_size", type=int, default=32)
    args = parser.parse_args()
    train_disease_classifier(args.data_dir, epochs=args.epochs, batch_size=args.batch_size)
