import streamlit as st
import numpy as np
import cv2
from datetime import datetime
import time

from model_utils import predict_image
from wdm_utils import get_market_price

def get_quality(defect):
    if defect == "good":
        return "High"
    elif defect == "knot":
        return "Medium"
    else:
        return "Low"

def get_quality_color(quality):
    colors = {
        "High": "#10B981",
        "Medium": "#F59E0B", 
        "Low": "#EF4444"
    }
    return colors.get(quality, "#6B7280")

def get_defect_emoji(defect):
    emojis = {
        "good": "✅",
        "crack": "⚠️",
        "knot": "🔴"
    }
    return emojis.get(defect, "❓")

def get_price_multiplier(defect):
    multipliers = {
        "good": 1.12,
        "knot": 0.90,
        "crack": 0.72
    }
    return multipliers.get(defect, 1.0)

def adjusted_price(value, defect):
    return round(float(value) * get_price_multiplier(defect), 2)

def resolve_theme(mode):
    if mode == "Auto":
        hour = datetime.now().hour
        return "Light" if 7 <= hour < 19 else "Dark"
    return mode

def apply_theme_css(mode):
    active = resolve_theme(mode)

    if active == "Light":
        colors = {
            "bg_start": "#eef7ff",
            "bg_end": "#fdf8f2",
            "card_start": "#ffffff",
            "card_end": "#f8fbff",
            "text": "#0f172a",
            "muted": "#475569",
            "accent": "#0ea5a4",
            "metric": "#0f766e",
            "button_start": "#0ea5a4",
            "button_end": "#f97316",
            "info_start": "#cffafe",
            "info_end": "#a7f3d0",
            "warn_start": "#ffedd5",
            "warn_end": "#fed7aa",
            "success_start": "#dcfce7",
            "success_end": "#bbf7d0",
            "sidebar_start": "#ecfeff",
            "sidebar_end": "#fff7ed",
            "blob_one": "rgba(14, 165, 164, 0.20)",
            "blob_two": "rgba(249, 115, 22, 0.18)",
            "grid": "rgba(15, 23, 42, 0.08)",
        }
    else:
        colors = {
            "bg_start": "#07121b",
            "bg_end": "#140f23",
            "card_start": "rgba(12, 24, 36, 0.78)",
            "card_end": "rgba(22, 34, 49, 0.78)",
            "text": "#e2e8f0",
            "muted": "#94a3b8",
            "accent": "#22d3ee",
            "metric": "#2dd4bf",
            "button_start": "#0ea5a4",
            "button_end": "#f97316",
            "info_start": "rgba(8, 47, 73, 0.9)",
            "info_end": "rgba(15, 118, 110, 0.85)",
            "warn_start": "rgba(124, 45, 18, 0.9)",
            "warn_end": "rgba(194, 65, 12, 0.85)",
            "success_start": "rgba(6, 78, 59, 0.9)",
            "success_end": "rgba(16, 185, 129, 0.85)",
            "sidebar_start": "#061018",
            "sidebar_end": "#0f1d2b",
            "blob_one": "rgba(34, 211, 238, 0.20)",
            "blob_two": "rgba(249, 115, 22, 0.18)",
            "grid": "rgba(148, 163, 184, 0.12)",
        }

    st.markdown(
        f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;800&family=JetBrains+Mono:wght@500&display=swap');

    @keyframes floatGlow {{
        0% {{ transform: translate3d(0, 0, 0) scale(1); }}
        50% {{ transform: translate3d(0, -12px, 0) scale(1.03); }}
        100% {{ transform: translate3d(0, 0, 0) scale(1); }}
    }}

    * {{
        font-family: 'Sora', 'Trebuchet MS', sans-serif;
    }}

    [data-testid="stAppViewContainer"]::before {{
        content: "";
        position: fixed;
        inset: -10% -5%;
        background:
            radial-gradient(circle at 16% 18%, {colors['blob_one']} 0%, transparent 42%),
            radial-gradient(circle at 84% 12%, {colors['blob_two']} 0%, transparent 46%),
            repeating-linear-gradient(115deg, transparent 0px, transparent 22px, {colors['grid']} 23px, transparent 24px);
        pointer-events: none;
        z-index: 0;
        animation: floatGlow 11s ease-in-out infinite;
    }}

    [data-testid="stAppViewContainer"] > .main {{
        position: relative;
        z-index: 1;
    }}

    .main, [data-testid="stAppViewContainer"] {{
        background: linear-gradient(140deg, {colors['bg_start']} 0%, {colors['bg_end']} 100%) !important;
    }}

    [data-testid="stSidebar"] {{
        background: linear-gradient(145deg, {colors['sidebar_start']} 0%, {colors['sidebar_end']} 100%) !important;
        border-right: 1px solid {colors['grid']} !important;
    }}

    .stTabs [data-baseweb="tab-list"] button {{
        font-size: 16px;
        font-weight: 700;
        color: {colors['text']} !important;
        border-radius: 18px !important;
        border: 1px solid {colors['grid']} !important;
        padding: 10px 16px !important;
        margin-right: 6px !important;
        backdrop-filter: blur(6px);
        background: linear-gradient(135deg, {colors['card_start']} 0%, {colors['card_end']} 100%) !important;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }}
    .stTabs [data-baseweb="tab-list"] button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 10px 24px {colors['blob_one']};
    }}
    .stTabs [data-baseweb="tab-list"] button[aria-selected="true"] {{
        color: {colors['accent']} !important;
        border: 1px solid {colors['accent']} !important;
        box-shadow: 0 0 0 1px {colors['accent']}, 0 12px 26px {colors['blob_one']} !important;
    }}

    .metric-card {{
        background: linear-gradient(145deg, {colors['card_start']} 0%, {colors['card_end']} 100%) !important;
        border-radius: 18px;
        padding: 20px;
        color: {colors['text']} !important;
        text-align: center;
        border: 1px solid {colors['grid']};
        box-shadow: 0 12px 28px rgba(2, 8, 23, 0.28);
        backdrop-filter: blur(8px);
    }}

    h1 {{
        font-size: 2.6em !important;
        font-weight: 900 !important;
        margin: 0 0 4px 0;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        text-shadow: 0 0 24px {colors['blob_one']};
    }}
    h2 {{
        color: {colors['accent']} !important;
        font-weight: 800;
        margin-top: 30px;
    }}

    h3, p, .stMarkdown, [data-testid="stMarkdownContainer"], [data-baseweb="base"] {{
        color: {colors['text']} !important;
    }}

    .stMetric {{
        background: linear-gradient(145deg, {colors['card_start']} 0%, {colors['card_end']} 100%) !important;
        border-radius: 16px;
        padding: 15px;
        border: 1px solid {colors['grid']};
        box-shadow: 0 8px 20px rgba(2, 8, 23, 0.25);
        backdrop-filter: blur(6px);
    }}

    .stMetric label, .stCaption {{
        color: {colors['muted']} !important;
    }}
    .stMetric .metric-value {{
        color: {colors['metric']} !important;
        font-size: 28px !important;
        font-weight: bold !important;
        text-shadow: 0 0 14px {colors['blob_one']};
    }}

    .stInfo {{
        background: linear-gradient(135deg, {colors['info_start']} 0%, {colors['info_end']} 100%) !important;
        border-left: 5px solid {colors['metric']} !important;
        color: {colors['text']} !important;
        border-radius: 14px !important;
        box-shadow: 0 8px 18px rgba(2, 8, 23, 0.20);
    }}
    .stWarning {{
        background: linear-gradient(135deg, {colors['warn_start']} 0%, {colors['warn_end']} 100%) !important;
        border-left: 5px solid #ff9500 !important;
        color: {colors['text']} !important;
        border-radius: 14px !important;
    }}
    .stSuccess {{
        background: linear-gradient(135deg, {colors['success_start']} 0%, {colors['success_end']} 100%) !important;
        border-left: 5px solid #00d9a3 !important;
        color: {colors['text']} !important;
        border-radius: 14px !important;
    }}

    .stExpander {{
        background: linear-gradient(145deg, {colors['card_start']} 0%, {colors['card_end']} 100%) !important;
        border: 1px solid {colors['grid']} !important;
        border-radius: 16px !important;
        box-shadow: 0 8px 20px rgba(2, 8, 23, 0.22);
    }}
    .stExpander > div > button {{
        color: {colors['text']} !important;
    }}

    .stFileUploader {{
        background: linear-gradient(145deg, {colors['card_start']} 0%, {colors['card_end']} 100%) !important;
        border: 2px dashed {colors['accent']} !important;
        border-radius: 18px !important;
    }}

    button {{
        background: linear-gradient(135deg, {colors['button_start']} 0%, {colors['button_end']} 100%) !important;
        color: #ffffff !important;
        border-radius: 12px !important;
        border: none !important;
        box-shadow: 0 10px 24px rgba(2, 8, 23, 0.30);
        transition: transform 0.15s ease, box-shadow 0.15s ease;
    }}
    button:hover {{
        transform: translateY(-1px);
        box-shadow: 0 14px 28px rgba(2, 8, 23, 0.35);
    }}
</style>
        """,
        unsafe_allow_html=True,
    )

# Page config
st.set_page_config(
    page_title="Smart Wood Quality Analyzer",
    page_icon="🪵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Header
st.markdown(
    """
    <h1 style='text-align:center;'>
        <span style='background: linear-gradient(90deg, #54f0ff, #9b87ff, #ff9ad5, #ffd166); -webkit-background-clip: text; background-clip: text; color: transparent; -webkit-text-fill-color: transparent;'>
            SMART WOOD QUALITY AND MARKET ANLYZER
        </span>
    </h1>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")

if "last_defect" not in st.session_state:
    st.session_state["last_defect"] = None

if "theme_mode" not in st.session_state:
    st.session_state["theme_mode"] = "Auto"

# Sidebar
with st.sidebar:
    st.markdown("### 📋 Instructions")
    st.info("""
    1. **Upload** a wood image (JPG, PNG)
    2. **Analyze** defects using AI
    3. **View** quality rating
    4. **Check** market prices in India
    """)
    st.markdown("### ⚙️ Settings")
    st.radio("Theme", ["Light", "Dark", "Auto"], key="theme_mode")
    st.caption(f"Active theme: {resolve_theme(st.session_state['theme_mode'])}")

apply_theme_css(st.session_state["theme_mode"])

# Main content
tab1, tab2, tab3 = st.tabs(["🔍 Scan & Analyze", "📊 Market Prices", "ℹ️ About"])

with tab1:
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 📤 Upload Wood Image")
        uploaded_file = st.file_uploader(
            "Choose an image",
            type=["jpg", "png", "jpeg"],
            label_visibility="collapsed"
        )
    
    if uploaded_file is not None:
        # Read file bytes FIRST before displaying
        file_bytes = np.asarray(bytearray(uploaded_file.read()), dtype=np.uint8)
        img = cv2.imdecode(file_bytes, 1)
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        
        with col2:
            st.image(img_rgb, caption="📸 Uploaded Image", use_container_width=True)
        
        # Analysis section
        with st.spinner("🤖 Analyzing wood quality..."):
            defect = predict_image(img)
            quality = get_quality(defect)
            st.session_state["last_defect"] = defect
        
        st.markdown("---")
        
        # Results section
        st.markdown("### 🎯 Analysis Results")
        
        res_col1, res_col2, res_col3 = st.columns(3)
        
        with res_col1:
            emoji = get_defect_emoji(defect)
            st.markdown(f"""
            <div class='metric-card'>
                <h3 style='font-size: 40px; margin: 0;'>{emoji}</h3>
                <p style='margin: 10px 0 0 0; font-size: 14px; opacity: 0.9; color: #a0a0a0;'>Defect Type</p>
                <p style='margin: 5px 0 0 0; font-size: 24px; font-weight: bold; color: #00d9ff;'>{defect.upper()}</p>
            </div>
            """, unsafe_allow_html=True)
        
        with res_col2:
            quality_color = get_quality_color(quality)
            st.markdown(f"""
            <div class='metric-card'>
                <h3 style='font-size: 40px; margin: 0;'>⭐</h3>
                <p style='margin: 10px 0 0 0; font-size: 14px; opacity: 0.9; color: #a0a0a0;'>Quality Rating</p>
                <p style='margin: 5px 0 0 0; font-size: 24px; font-weight: bold; color: {quality_color};'>{quality}</p>
            </div>
            """, unsafe_allow_html=True)
        
        with res_col3:
            quality_value = {"High": 100, "Medium": 60, "Low": 30}.get(quality, 0)
            st.markdown(f"""
            <div class='metric-card'>
                <h3 style='font-size: 40px; margin: 0;'>📈</h3>
                <p style='margin: 10px 0 0 0; font-size: 14px; opacity: 0.9; color: #a0a0a0;'>Score</p>
                <p style='margin: 5px 0 0 0; font-size: 24px; font-weight: bold; color: #00d9ff;'>{quality_value}%</p>
            </div>
            """, unsafe_allow_html=True)
        
        # Quality bar
        quality_values = {"High": 100, "Medium": 60, "Low": 30}
        quality_level = quality_values.get(quality, 0)
        st.progress(quality_level / 100, text=f"Quality Score: {quality_level}/100")
    
    else:
        col_empty1, col_empty2, col_empty3 = st.columns([1, 2, 1])
        with col_empty2:
            st.markdown("""
            <div style='text-align: center; padding: 50px 20px;'>
                <h2 style='font-size: 60px; margin: 0;'>📁</h2>
                <p style='font-size: 18px; color: #667eea;'>Upload a wood image to begin analysis</p>
                <p style='color: #999; font-size: 14px;'>Supported formats: JPG, PNG, JPEG</p>
            </div>
            """, unsafe_allow_html=True)

with tab2:
    st.markdown("### 💹 Indian Wood Market Prices (Real-Time)")
    
    refresh_col1, refresh_col2 = st.columns([3, 1])
    with refresh_col2:
        if st.button("🔄 Refresh Prices", use_container_width=True, key=f"refresh_{time.time()}"):
            st.rerun()
    
    with st.spinner("📡 Fetching live market data..."):
        market_data = get_market_price()
    
    if market_data.get("status") == "ok":
        summary = market_data.get("summary", {})
        
        # Info card
        st.info(
            f"✅ **Data from {market_data.get('sources_succeeded', 0)}/{market_data.get('sources_attempted', 0)} sources** | "
            f"🕐 **Last fetched**: {market_data.get('updated_at_utc', 'N/A')} | "
            f"📊 **Timestamp**: {datetime.now().strftime('%H:%M:%S')}"
        )
        
        selected_defect = st.session_state.get("last_defect")
        price_heading = "#### 💰 Price Range (INR)"

        if selected_defect:
            defect_emoji = get_defect_emoji(selected_defect)
            multiplier = get_price_multiplier(selected_defect)
            st.info(
                f"{defect_emoji} **Photo-aware estimate enabled** | "
                f"Detected: **{selected_defect.upper()}** | "
                f"Multiplier: **{multiplier:.2f}x** on live web prices"
            )
            min_p = adjusted_price(summary.get('min_inr', 0), selected_defect)
            avg_p = adjusted_price(summary.get('avg_inr', 0), selected_defect)
            median_p = adjusted_price(summary.get('median_inr', 0), selected_defect)
            price_heading = "#### 💰 Estimated Price Summary For This Uploaded Wood (INR)"
        else:
            min_p = summary.get('min_inr', 0)
            avg_p = summary.get('avg_inr', 0)
            median_p = summary.get('median_inr', 0)

        # Variation indicator based on typical market price (median)
        range_pct = ((median_p - min_p) / min_p * 100) if min_p > 0 else 0
        
        st.markdown(f"""
        <div style='background: linear-gradient(135deg, #1e2749 0%, #2a3f5f 100%); border-left: 5px solid #00d9ff; 
                    padding: 15px; border-radius: 8px; margin-bottom: 15px;'>
            <p style='color: #a0a0a0; margin: 0; font-size: 12px;'>📌 Price Variation (Minimum to Median)</p>
            <p style='color: #00d9ff; margin: 5px 0 0 0; font-size: 16px; font-weight: bold;'>
                ₹{min_p} → ₹{median_p} ({range_pct:.1f}% spread)
            </p>
        </div>
        """, unsafe_allow_html=True)
        st.caption(
            "Minimum = lower cleaned quote, Average = trimmed market level, "
            "Median = typical price after filtering non-comparable outliers."
        )
        
        # Metrics
        st.markdown(price_heading)
        mc1, mc2, mc3 = st.columns(3)
        
        with mc1:
            st.markdown("""
            <div class='metric-card'>
                <p style='margin: 0; font-size: 12px; color: #a0a0a0;'>🔻 Minimum</p>
                <p style='margin: 8px 0 0 0; font-size: 22px; font-weight: bold; color: #00d9ff;'>₹""" + str(min_p) + """</p>
            </div>
            """, unsafe_allow_html=True)
        
        with mc2:
            st.markdown("""
            <div class='metric-card'>
                <p style='margin: 0; font-size: 12px; color: #a0a0a0;'>📊 Average</p>
                <p style='margin: 8px 0 0 0; font-size: 22px; font-weight: bold; color: #00d9ff;'>₹""" + str(avg_p) + """</p>
            </div>
            """, unsafe_allow_html=True)
        
        with mc3:
            st.markdown("""
            <div class='metric-card'>
                <p style='margin: 0; font-size: 12px; color: #a0a0a0;'>📈 Median</p>
                <p style='margin: 8px 0 0 0; font-size: 22px; font-weight: bold; color: #00d9ff;'>₹""" + str(median_p) + """</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.caption(summary.get("unit", ""))
        if summary.get("usd_to_inr_rate"):
            st.caption(f"💱 USD to INR rate: {summary.get('usd_to_inr_rate')}")
        
        # Sources used
        st.markdown("#### 📍 Sources (Click to Expand)")
        for idx, row in enumerate(market_data.get("extracted_prices", []), 1):
            source_url = row.get('source')
            source_name = source_url.split('//')[1].split('/')[0] if '//' in source_url else source_url

            with st.expander(f"**#{idx} {source_name}**"):
                st.markdown(f"**Resource:** [{source_url}]({source_url})")
    
    else:
        st.warning("⚠️ No usable web price data extracted right now.")
        st.write(f"Attempted sources: {market_data.get('sources_attempted', 0)}")

with tab3:
    col_about1, col_about2 = st.columns(2)
    
    with col_about1:
        st.markdown("### 🤖 How It Works")
        st.markdown("""
        1. **Image Upload**: Submit a wood image
        2. **CNN Analysis**: Deep learning model detects defects
        3. **Classification**: Defects classified as:
           - ✅ **Good** - High quality, no defects
           - 🔴 **Knot** - Medium quality, knots present
           - ⚠️ **Crack** - Low quality, cracks detected
        4. **Market Data**: Real-time INR prices from India
        """)
    
    with col_about2:
        st.markdown("### 📊 Model Info")
        st.markdown("""
        - **Architecture**: Transfer Learning (MobileNetV2)
        - **Training Data**: 349 images (349 train, 86 validation)
        - **Accuracy**: ~73% validation accuracy
        - **Input Size**: 224×224 pixels
        - **Classes**: 3 (Good, Crack, Knot)
        """)
    
    st.markdown("---")
    st.markdown("### 🌍 Data Sources")
    st.markdown("""
    - **Market Prices**: IndiaMART, Housing.com, TradeIndia, TradingEconomics
    - **Exchange Rate**: Live forex API
    - **Last Updated**: %s
    """ % datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
