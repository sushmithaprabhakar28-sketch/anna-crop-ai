"""
ANNA Crop Disease Classification – TensorFlow/Keras Training Script Template
---------------------------------------------------------------------------
Train a MobileNetV2 transfer-learning classifier on your organized dataset:

dataset/
  train/
    Tomato___Early_blight/
    Tomato___Healthy/
    Rice___Blast/
    ...
  val/
    Tomato___Early_blight/
    Tomato___Healthy/
    ...

Output:
  ml/model/anna_model.keras
  ml/class_labels.json  (automatically updated with exact class order!)

Recommended runtime: Python 3.10–3.12 with tensorflow>=2.16.0
"""

from pathlib import Path
import json
import sys


def main():
    try:
        import tensorflow as tf
        from tensorflow.keras import layers, models
    except ImportError:
        print("TensorFlow is not installed. Run: pip install tensorflow>=2.16.0")
        sys.exit(1)

    dataset_dir = Path("dataset")
    train_dir = dataset_dir / "train"
    val_dir = dataset_dir / "val"
    if not train_dir.exists() or not val_dir.exists():
        print(f"Expected {train_dir} and {val_dir}. Organize images by class folder first.")
        sys.exit(1)

    img_size = (224, 224)
    batch_size = 32
    epochs = 15

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir, image_size=img_size, batch_size=batch_size, label_mode="categorical"
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir, image_size=img_size, batch_size=batch_size, label_mode="categorical"
    )

    class_names = train_ds.class_names
    print(f"Detected {len(class_names)} classes:", class_names)

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.cache().shuffle(500).prefetch(buffer_size=autotune)
    val_ds = val_ds.cache().prefetch(buffer_size=autotune)

    data_augmentation = tf.keras.Sequential([
        layers.RandomFlip("horizontal_and_vertical"),
        layers.RandomRotation(0.15),
        layers.RandomZoom(0.15),
        layers.RandomContrast(0.1),
    ])

    base = tf.keras.applications.MobileNetV2(
        input_shape=(224, 224, 3), include_top=False, weights="imagenet"
    )
    base.trainable = False

    inputs = tf.keras.Input(shape=(224, 224, 3))
    x = data_augmentation(inputs)
    x = layers.Rescaling(1.0 / 255.0)(x)
    x = base(x, training=False)
    x = layers.GlobalAveragePooling2D()(x)
    x = layers.Dropout(0.3)(x)
    outputs = layers.Dense(len(class_names), activation="softmax")(x)

    model = models.Model(inputs, outputs)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )

    callbacks = [
        tf.keras.callbacks.EarlyStopping(patience=4, restore_best_weights=True),
        tf.keras.callbacks.ReduceLROnPlateau(factor=0.3, patience=2),
    ]

    model.fit(train_ds, validation_data=val_ds, epochs=epochs, callbacks=callbacks)

    # Optional fine-tuning
    base.trainable = True
    for layer in base.layers[:-30]:
        layer.trainable = False

    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-5),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.fit(train_ds, validation_data=val_ds, epochs=8, callbacks=callbacks)

    out_model = Path(__file__).parent / "model" / "anna_model.keras"
    out_model.parent.mkdir(parents=True, exist_ok=True)
    model.save(out_model)

    labels_path = Path(__file__).parent / "class_labels.json"
    labels_path.write_text(
        json.dumps(
            {
                "input_size": [224, 224],
                "preprocessing": "rescale_0_1",
                "labels": class_names,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved model to {out_model} and labels to {labels_path}.")


if __name__ == "__main__":
    main()
