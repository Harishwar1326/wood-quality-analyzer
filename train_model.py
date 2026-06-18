import os
import json
import numpy as np
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout, GlobalAveragePooling2D, Input
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ReduceLROnPlateau, ModelCheckpoint
from tensorflow.keras.applications import MobileNetV2

# Dataset path
DATASET_PATH = "dataset"

# Use augmentation only for training.
train_datagen = ImageDataGenerator(
    rescale=1./255,
    validation_split=0.2,
    rotation_range=20,
    width_shift_range=0.2,
    height_shift_range=0.2,
    shear_range=0.2,
    zoom_range=0.2,
    horizontal_flip=True,
    fill_mode='nearest'
)

val_datagen = ImageDataGenerator(rescale=1./255, validation_split=0.2)

train = train_datagen.flow_from_directory(
    DATASET_PATH,
    target_size=(224,224),
    batch_size=16,
    class_mode='categorical',
    subset='training'
)

val = val_datagen.flow_from_directory(
    DATASET_PATH,
    target_size=(224,224),
    batch_size=16,
    class_mode='categorical',
    subset='validation'
)

# Save a deterministic class order for inference.
class_names = [name for name, _ in sorted(train.class_indices.items(), key=lambda x: x[1])]

# Balanced class weights help avoid bias toward frequent classes.
class_counts = np.bincount(train.classes)
total = np.sum(class_counts)
num_classes = len(class_counts)
class_weights = {
    i: total / (num_classes * count) for i, count in enumerate(class_counts) if count > 0
}

base_model = MobileNetV2(include_top=False, weights="imagenet", input_shape=(224, 224, 3))
base_model.trainable = False

model = Sequential([
    Input(shape=(224, 224, 3)),
    base_model,
    GlobalAveragePooling2D(),
    Dense(128, activation='relu'),
    Dropout(0.4),
    Dense(len(class_names), activation='softmax')
])

model.compile(optimizer=Adam(learning_rate=0.001), loss='categorical_crossentropy', metrics=['accuracy'])

callbacks = [
    EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True),
    ReduceLROnPlateau(monitor="val_loss", factor=0.3, patience=2, min_lr=1e-6),
    ModelCheckpoint("model/best_wood_model.keras", monitor="val_accuracy", save_best_only=True)
]

print("Training transfer-learning model...")
history_1 = model.fit(
    train,
    validation_data=val,
    epochs=15,
    class_weight=class_weights,
    callbacks=callbacks
)

print("Fine-tuning top MobileNetV2 layers...")
base_model.trainable = True
for layer in base_model.layers[:-30]:
    layer.trainable = False
for layer in base_model.layers:
    if isinstance(layer, tf.keras.layers.BatchNormalization):
        layer.trainable = False

model.compile(optimizer=Adam(learning_rate=1e-5), loss='categorical_crossentropy', metrics=['accuracy'])

history_2 = model.fit(
    train,
    validation_data=val,
    epochs=10,
    class_weight=class_weights,
    callbacks=callbacks
)

# Save model
os.makedirs("model", exist_ok=True)
model.save("model/wood_model.h5")
model.save("model/wood_model.keras")

with open("model/class_names.json", "w", encoding="utf-8") as f:
    json.dump(class_names, f)

print("✅ Model trained and saved!")