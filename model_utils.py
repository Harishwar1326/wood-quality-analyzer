import numpy as np
import cv2
import json
import re
import zipfile
from pathlib import Path
import h5py
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.layers import Dense, Dropout, GlobalAveragePooling2D, Input
from tensorflow.keras.models import Sequential
from tensorflow.keras.models import load_model


CLASS_FILE = Path("model/class_names.json")
if CLASS_FILE.exists():
    with open(CLASS_FILE, "r", encoding="utf-8") as f:
        classes = json.load(f)
else:
    # Fallback if class mapping file does not exist yet.
    classes = ["crack", "good", "knot"]


def _snake_case(name):
    value = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    value = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", value).lower()
    return value.replace("1_d", "1d").replace("2_d", "2d").replace("3_d", "3d")


def _keras3_group_names(layers):
    counts = {}
    names = []
    for layer in layers:
        base = _snake_case(layer["class_name"])
        index = counts.get(base, 0)
        counts[base] = index + 1
        names.append(base if index == 0 else f"{base}_{index}")
    return names


def _build_model():
    base_model = MobileNetV2(include_top=False, weights=None, input_shape=(224, 224, 3))
    return Sequential(
        [
            Input(shape=(224, 224, 3)),
            base_model,
            GlobalAveragePooling2D(),
            Dense(128, activation="relu"),
            Dropout(0.4),
            Dense(len(classes), activation="softmax"),
        ]
    )


def _load_keras3_archive_weights(path):
    model = _build_model()

    with zipfile.ZipFile(path, "r") as archive:
        config = json.loads(archive.read("config.json"))
        weights_file = h5py.File(archive.open("model.weights.h5"), "r")

        arrays = []
        functional_layers = config["config"]["layers"][1]["config"]["layers"]
        saved_layers = weights_file["layers"]["functional"]["layers"]

        for group_name in _keras3_group_names(functional_layers):
            vars_group = saved_layers[group_name]["vars"]
            for key in sorted(vars_group.keys(), key=int):
                arrays.append(vars_group[key][()])

        for group_name in ("dense", "dense_1"):
            vars_group = weights_file["layers"][group_name]["vars"]
            for key in sorted(vars_group.keys(), key=int):
                arrays.append(vars_group[key][()])

    if len(arrays) != len(model.weights):
        raise ValueError(
            f"Model weight count mismatch: expected {len(model.weights)}, found {len(arrays)}"
        )

    for variable, value in zip(model.weights, arrays):
        if tuple(variable.shape) != value.shape:
            raise ValueError(
                f"Model weight shape mismatch for {variable.name}: "
                f"expected {tuple(variable.shape)}, found {value.shape}"
            )
        variable.assign(value)

    return model


def _load_model(path):
    try:
        return load_model(path)
    except TypeError as exc:
        if Path(path).suffix != ".keras":
            raise
        if "InputLayer" not in str(exc) and "batch_shape" not in str(exc):
            raise
        return _load_keras3_archive_weights(path)


model_path = "model/wood_model.keras" if Path("model/wood_model.keras").exists() else "model/wood_model.h5"
model = _load_model(model_path)

def predict_image(img):
    # Keras image loaders are RGB; OpenCV gives BGR by default.
    img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    input_h, input_w = model.input_shape[1], model.input_shape[2]
    img = cv2.resize(img, (input_w, input_h))
    img = img / 255.0
    img = np.expand_dims(img, axis=0)

    pred = model.predict(img, verbose=0)
    return classes[np.argmax(pred)]
