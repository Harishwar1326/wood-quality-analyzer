# Smart Wood Quality Analyzer

Smart Wood Quality Analyzer is a Streamlit web application that analyzes uploaded wood surface images and estimates wood quality. It uses a TensorFlow/Keras image classification model to detect whether the wood appears to be good, cracked, or knot-affected, then combines that result with live India-focused market price data.

## Features

- Upload wood images in JPG, JPEG, or PNG format.
- Classify wood surface condition into three classes:
  - `good`: high-quality wood with no obvious defect
  - `knot`: medium-quality wood with knots
  - `crack`: low-quality wood with cracks
- Show quality rating, defect type, and quality score.
- Fetch live wood/timber price information from public web sources.
- Adjust market price estimates based on detected wood quality.
- Light, dark, and auto theme modes.
- Includes training script, trained model files, Dockerfile, and Render deployment config.

## Project Structure

```text
wood_quality_analyzer/
|-- app.py                  # Main Streamlit application
|-- model_utils.py           # Model loading and image prediction helper
|-- wdm_utils.py             # Web data mining utilities for market prices
|-- train_model.py           # Model training and fine-tuning script
|-- test_scraper.py          # Script to test live price scraping
|-- debug_cache.py           # Extra scraper/debug helper
|-- requirements.txt         # Python dependencies
|-- Dockerfile               # Docker deployment setup
|-- render.yaml              # Render deployment configuration
|-- dataset/
|   |-- crack/               # Crack defect training images
|   |-- good/                # Good wood training images
|   `-- knot/                # Knot defect training images
`-- model/
    |-- wood_model.keras     # Main trained Keras model
    |-- wood_model.h5        # Alternative/fallback model format
    |-- best_wood_model.keras
    `-- class_names.json     # Class order used during inference
```

## Tech Stack

- Python 3.11
- Streamlit
- TensorFlow/Keras
- MobileNetV2 transfer learning
- OpenCV
- NumPy
- Requests
- BeautifulSoup4
- Docker

## Requirements

Install Python 3.11 before running the project. The app depends on the packages listed in `requirements.txt`:

```text
streamlit
numpy
opencv-python-headless
tensorflow-cpu
requests
beautifulsoup4
```

The market-price feature needs an active internet connection because it requests external web pages and an exchange-rate API.

## How to Run Locally

### 1. Open the project folder

```powershell
cd "C:\Users\haris\Desktop\APP_&_PROJECTS\PROJECT\projects\wood_quality_analyzer"
```

### 2. Create a virtual environment

```powershell
python -m venv .venv
```

### 3. Activate the virtual environment

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Then activate the environment again.

### 4. Install dependencies

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Start the Streamlit app

```powershell
streamlit run app.py
```

Streamlit will show a local URL, usually:

```text
http://localhost:8501
```

Open that URL in your browser, upload a wood image, and view the prediction and market-price estimate.

## How to Use the App

1. Go to the **Scan & Analyze** tab.
2. Upload a wood image in JPG, JPEG, or PNG format.
3. Wait for the model to classify the image.
4. Review:
   - detected defect type
   - quality rating
   - quality score
5. Open the **Market Prices** tab to fetch India-focused wood price data.
6. If you already uploaded an image, the price estimate is adjusted using the detected quality:
   - good: higher multiplier
   - knot: medium multiplier
   - crack: lower multiplier

## Model Details

The classifier is built with transfer learning using MobileNetV2.

- Input image size: `224 x 224`
- Classes: `crack`, `good`, `knot`
- Saved model path used by the app: `model/wood_model.keras`
- Fallback model path: `model/wood_model.h5`
- Class mapping file: `model/class_names.json`

The current dataset contains:

| Class | Images |
|---|---:|
| crack | 165 |
| good | 110 |
| knot | 165 |

## Retraining the Model

The dataset must follow this folder format:

```text
dataset/
|-- crack/
|-- good/
`-- knot/
```

Each folder should contain images for that class. To train the model:

```powershell
python train_model.py
```

The training script:

- loads images from `dataset/`
- creates an 80/20 training/validation split
- applies image augmentation to training data
- trains a MobileNetV2 transfer-learning model
- fine-tunes the top MobileNetV2 layers
- saves models into `model/`
- writes class order to `model/class_names.json`

Generated/updated files:

```text
model/best_wood_model.keras
model/wood_model.keras
model/wood_model.h5
model/class_names.json
```

## Testing the Market Price Scraper

To test live market-price extraction without opening the Streamlit UI:

```powershell
python test_scraper.py
```

For additional debugging:

```powershell
python debug_cache.py
```

These scripts call `get_market_price()` from `wdm_utils.py` and print extracted prices, source counts, summaries, and failures.

## Run with Docker

Build the image:

```powershell
docker build -t wood-quality-analyzer .
```

Run the container:

```powershell
docker run -p 8501:8501 wood-quality-analyzer
```

Then open:

```text
http://localhost:8501
```

The Dockerfile runs:

```text
streamlit run app.py --server.address=0.0.0.0 --server.port=${PORT:-8501}
```

## Deploy on Render

This project includes `render.yaml` for Docker-based Render deployment.

Render settings:

- Service type: web
- Runtime: Docker
- Health check path: `/`
- Default exposed app port: controlled by Render's `PORT` environment variable

Basic deployment flow:

1. Push the project to GitHub.
2. Create a new Render web service from the repository.
3. Render should detect `render.yaml`.
4. Deploy the Docker service.

## Important Notes

- The app loads the model when `model_utils.py` is imported, so `model/wood_model.keras` or `model/wood_model.h5` must exist before starting the app.
- Market prices are web-extracted estimates, not guaranteed official prices.
- Some external sources may block scraping or change their page layout, which can reduce price extraction accuracy.
- `opencv-python-headless` is used because this project runs in a web/server environment.
- TensorFlow model files can be large, so deployment may take time on free hosting plans.

## Common Issues

### Streamlit command not found

Make sure the virtual environment is active, then reinstall requirements:

```powershell
pip install -r requirements.txt
```

### TensorFlow installation fails

Use Python 3.11 and install the exact versions from `requirements.txt`.

### App starts but prediction fails

Check that these files exist:

```text
model/wood_model.keras
model/class_names.json
```

If the Keras model is missing, retrain with:

```powershell
python train_model.py
```

### Market prices do not load

Check internet access. The scraper depends on external websites and may fail if a website blocks requests or changes its HTML.

## License

No license file is currently included. Add a license before publishing or distributing this project publicly.
