from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable

import pandas as pd
import streamlit as st
from PIL import Image, ImageStat


st.set_page_config(
    page_title="AgriSense AI",
    page_icon="AS",
    layout="wide",
    initial_sidebar_state="expanded",
)


@dataclass(frozen=True)
class CropProfile:
    name: str
    season: str
    soil: tuple[str, ...]
    ph: tuple[float, float]
    temp: tuple[int, int]
    rainfall: tuple[int, int]
    humidity: tuple[int, int]
    nitrogen: tuple[int, int]
    phosphorus: tuple[int, int]
    potassium: tuple[int, int]
    water_need: str
    market_risk: str
    base_yield_ton_per_acre: float
    price_per_ton: int
    notes: str


CROPS: tuple[CropProfile, ...] = (
    CropProfile(
        "Rice",
        "Kharif",
        ("Clay", "Loamy", "Silty"),
        (5.5, 7.5),
        (22, 34),
        (900, 2200),
        (65, 95),
        (70, 140),
        (35, 80),
        (35, 90),
        "High",
        "Medium",
        2.4,
        22000,
        "Best where standing water or reliable irrigation is available.",
    ),
    CropProfile(
        "Wheat",
        "Rabi",
        ("Loamy", "Clay", "Sandy loam"),
        (6.0, 7.8),
        (12, 26),
        (300, 900),
        (45, 75),
        (60, 125),
        (30, 70),
        (25, 65),
        "Medium",
        "Low",
        1.8,
        24000,
        "Performs well with cool nights and balanced nitrogen.",
    ),
    CropProfile(
        "Maize",
        "Kharif",
        ("Loamy", "Sandy loam", "Silty"),
        (5.8, 7.4),
        (18, 32),
        (500, 1100),
        (50, 85),
        (80, 160),
        (35, 85),
        (35, 90),
        "Medium",
        "Medium",
        2.2,
        21000,
        "A strong option when drainage is good and nitrogen is adequate.",
    ),
    CropProfile(
        "Cotton",
        "Kharif",
        ("Black", "Loamy", "Clay"),
        (6.0, 8.0),
        (21, 36),
        (450, 1000),
        (45, 80),
        (45, 110),
        (25, 65),
        (45, 110),
        "Medium",
        "High",
        0.75,
        68000,
        "Needs warm weather, deep soil, and careful pest scouting.",
    ),
    CropProfile(
        "Sugarcane",
        "Annual",
        ("Loamy", "Clay", "Silty"),
        (6.0, 8.0),
        (21, 35),
        (1000, 2500),
        (60, 90),
        (90, 180),
        (40, 90),
        (60, 140),
        "High",
        "Medium",
        34.0,
        3600,
        "High biomass crop; plan irrigation and nutrient supply early.",
    ),
    CropProfile(
        "Tomato",
        "All season",
        ("Loamy", "Sandy loam"),
        (6.0, 7.2),
        (18, 30),
        (400, 900),
        (50, 80),
        (50, 120),
        (40, 90),
        (60, 140),
        "Medium",
        "High",
        9.0,
        12000,
        "Good profit potential, but disease and price swings need attention.",
    ),
    CropProfile(
        "Groundnut",
        "Kharif",
        ("Sandy loam", "Loamy"),
        (5.8, 7.2),
        (20, 33),
        (450, 900),
        (45, 75),
        (20, 60),
        (30, 70),
        (35, 85),
        "Low",
        "Medium",
        0.9,
        62000,
        "Fits lighter soils and moderate rainfall; avoid waterlogging.",
    ),
    CropProfile(
        "Soybean",
        "Kharif",
        ("Loamy", "Clay", "Silty"),
        (6.0, 7.5),
        (20, 32),
        (500, 1000),
        (50, 85),
        (20, 70),
        (35, 80),
        (35, 90),
        "Medium",
        "Medium",
        0.95,
        46000,
        "Responds well to good drainage and seed inoculation.",
    ),
    CropProfile(
        "Chickpea",
        "Rabi",
        ("Sandy loam", "Loamy", "Black"),
        (6.0, 8.0),
        (12, 28),
        (250, 650),
        (35, 65),
        (15, 55),
        (25, 65),
        (25, 70),
        "Low",
        "Low",
        0.8,
        58000,
        "A resilient pulse crop for lower rainfall and residual soil moisture.",
    ),
    CropProfile(
        "Millet",
        "Kharif",
        ("Sandy", "Sandy loam", "Loamy"),
        (5.5, 8.0),
        (24, 38),
        (250, 650),
        (35, 65),
        (20, 70),
        (15, 50),
        (20, 65),
        "Low",
        "Low",
        0.75,
        32000,
        "Useful for heat, drought, and lower input conditions.",
    ),
)


DISEASE_KNOWLEDGE = {
    "Rice": {
        "brown spots": ("Brown spot", "Use clean seed, improve potassium, and avoid drought stress."),
        "blast": ("Rice blast", "Avoid excess nitrogen, improve spacing, and use a labeled fungicide if spreading."),
        "yellowing": ("Nitrogen deficiency", "Apply split nitrogen after checking field moisture and growth stage."),
    },
    "Wheat": {
        "rust": ("Leaf rust", "Scout nearby plots and use resistant varieties or a labeled fungicide at early spread."),
        "yellowing": ("Nutrient stress", "Check nitrogen and sulfur, then correct with a measured top dressing."),
        "wilting": ("Root stress", "Inspect roots for rot and reduce waterlogging."),
    },
    "Tomato": {
        "spots": ("Early blight", "Remove infected leaves, mulch soil, and rotate with non-solanaceous crops."),
        "curling": ("Leaf curl complex", "Control whiteflies, remove severely affected plants, and use resistant seedlings."),
        "wilting": ("Bacterial wilt risk", "Avoid moving soil between beds and improve drainage."),
    },
    "Cotton": {
        "curling": ("Leaf curl virus risk", "Control whitefly vectors and remove infected volunteer plants."),
        "holes": ("Bollworm or chewing pest", "Use pheromone traps and threshold-based pest control."),
        "yellowing": ("Nutrient or water stress", "Check irrigation interval and potassium status."),
    },
    "Maize": {
        "holes": ("Fall armyworm risk", "Inspect whorls, remove egg masses, and treat early larvae when threshold is crossed."),
        "yellowing": ("Nitrogen deficiency", "Apply nitrogen in splits and check soil compaction."),
        "spots": ("Leaf spot disease", "Improve airflow and avoid overhead irrigation late in the day."),
    },
}


def score_range(value: float, ideal: tuple[float, float], tolerance: float) -> float:
    low, high = ideal
    if low <= value <= high:
        return 1.0

    distance = min(abs(value - low), abs(value - high))
    return max(0.0, 1.0 - distance / tolerance)


def crop_score(
    crop: CropProfile,
    soil_type: str,
    season: str,
    ph: float,
    temperature: float,
    rainfall: float,
    humidity: float,
    nitrogen: float,
    phosphorus: float,
    potassium: float,
    irrigation: str,
) -> tuple[int, list[str]]:
    reasons: list[str] = []
    score = 0.0

    soil_match = soil_type in crop.soil
    score += 1.2 if soil_match else 0.25
    reasons.append("soil match" if soil_match else "soil adaptation may need management")

    season_match = crop.season == season or crop.season == "All season" or season == "All season"
    score += 1.0 if season_match else 0.2
    reasons.append("season fit" if season_match else "season mismatch")

    range_checks = (
        ("pH", ph, crop.ph, 2.0),
        ("temperature", temperature, crop.temp, 12.0),
        ("rainfall", rainfall, crop.rainfall, 900.0),
        ("humidity", humidity, crop.humidity, 40.0),
        ("nitrogen", nitrogen, crop.nitrogen, 100.0),
        ("phosphorus", phosphorus, crop.phosphorus, 70.0),
        ("potassium", potassium, crop.potassium, 100.0),
    )

    for label, value, ideal, tolerance in range_checks:
        fit = score_range(value, ideal, tolerance)
        score += fit
        if fit >= 0.95:
            reasons.append(f"{label} in range")
        elif fit < 0.45:
            reasons.append(f"{label} needs correction")

    if irrigation == "Limited" and crop.water_need == "High":
        score -= 1.1
        reasons.append("limited irrigation pressure")
    elif irrigation == "Reliable" and crop.water_need in {"High", "Medium"}:
        score += 0.35
        reasons.append("irrigation support")

    normalized = round(max(0.0, min(score / 9.55, 1.0)) * 100)
    return normalized, reasons


def build_recommendations(inputs: dict[str, float | str]) -> pd.DataFrame:
    rows = []
    for crop in CROPS:
        score, reasons = crop_score(
            crop,
            str(inputs["soil_type"]),
            str(inputs["season"]),
            float(inputs["ph"]),
            float(inputs["temperature"]),
            float(inputs["rainfall"]),
            float(inputs["humidity"]),
            float(inputs["nitrogen"]),
            float(inputs["phosphorus"]),
            float(inputs["potassium"]),
            str(inputs["irrigation"]),
        )
        rows.append(
            {
                "Crop": crop.name,
                "Fit score": score,
                "Water need": crop.water_need,
                "Market risk": crop.market_risk,
                "Expected yield": crop.base_yield_ton_per_acre,
                "Why": ", ".join(reasons[:5]),
                "Notes": crop.notes,
            }
        )

    return pd.DataFrame(rows).sort_values("Fit score", ascending=False).reset_index(drop=True)


def estimate_irrigation(
    crop_name: str,
    crop_stage: str,
    acres: float,
    soil_moisture: int,
    days_since_water: int,
    expected_rainfall: float,
    temperature: float,
) -> dict[str, float | str]:
    base_mm = {
        "Low": 18,
        "Medium": 28,
        "High": 42,
    }
    stage_factor = {
        "Seedling": 0.65,
        "Vegetative": 0.95,
        "Flowering": 1.2,
        "Fruiting / grain fill": 1.1,
        "Maturity": 0.7,
    }
    crop = next((item for item in CROPS if item.name == crop_name), CROPS[0])
    heat_factor = 1.15 if temperature >= 34 else 0.9 if temperature <= 18 else 1.0
    moisture_factor = max(0.25, (100 - soil_moisture) / 65)
    delay_factor = min(1.35, 1 + days_since_water * 0.035)
    rain_credit = max(0, expected_rainfall * 0.65)

    needed_mm = max(
        0,
        base_mm[crop.water_need]
        * stage_factor[crop_stage]
        * heat_factor
        * moisture_factor
        * delay_factor
        - rain_credit,
    )
    liters = needed_mm * acres * 4046.86
    if needed_mm <= 4:
        action = "Hold irrigation and recheck soil moisture within 24 hours."
    elif needed_mm <= 18:
        action = "Run a light irrigation cycle."
    else:
        action = "Plan a full irrigation cycle and split it if runoff starts."

    return {
        "needed_mm": round(needed_mm, 1),
        "liters": round(liters),
        "action": action,
    }


def diagnose_symptoms(crop: str, symptoms: Iterable[str], notes: str) -> tuple[str, int, list[str]]:
    text = " ".join([*symptoms, notes]).lower()
    matches: list[tuple[str, str]] = []
    for keyword, result in DISEASE_KNOWLEDGE.get(crop, {}).items():
        if keyword in text:
            matches.append(result)

    if not matches:
        if "yellow" in text or "pale" in text:
            matches.append(("Nutrient stress", "Check nitrogen, sulfur, root health, and irrigation uniformity."))
        elif "white" in text or "powder" in text:
            matches.append(("Powdery mildew risk", "Increase airflow and use a labeled fungicide if disease spreads."))
        elif "rot" in text or "soft" in text:
            matches.append(("Root or fruit rot risk", "Improve drainage and remove infected plant material."))
        else:
            matches.append(("General crop stress", "Scout multiple plants, compare affected and healthy areas, and test soil moisture."))

    confidence = min(92, 52 + len(matches) * 16 + min(14, len(text) // 35))
    diagnosis = matches[0][0]
    actions = [item[1] for item in matches[:3]]
    return diagnosis, confidence, actions


def analyze_leaf_image(image: Image.Image) -> dict[str, float | str]:
    thumbnail = image.convert("RGB")
    thumbnail.thumbnail((350, 350))
    pixels = list(thumbnail.getdata())
    total = max(1, len(pixels))

    green = sum(1 for r, g, b in pixels if g > r * 1.08 and g > b * 1.08 and g > 55)
    yellow = sum(1 for r, g, b in pixels if r > 110 and g > 95 and b < 105 and abs(r - g) < 75)
    brown = sum(1 for r, g, b in pixels if r > 70 and g > 40 and b < 75 and r > g * 1.08)
    dark = sum(1 for r, g, b in pixels if (r + g + b) / 3 < 55)

    stat = ImageStat.Stat(thumbnail)
    brightness = sum(stat.mean) / 3
    stress_ratio = (yellow + brown + dark * 0.45) / total

    if stress_ratio < 0.12 and green / total > 0.45:
        signal = "Healthy color balance"
    elif yellow > brown:
        signal = "Yellowing stress signal"
    elif brown > yellow:
        signal = "Necrotic or dry tissue signal"
    else:
        signal = "Mixed stress signal"

    return {
        "green": round(green / total * 100, 1),
        "yellow": round(yellow / total * 100, 1),
        "brown": round(brown / total * 100, 1),
        "brightness": round(brightness, 1),
        "stress": round(stress_ratio * 100, 1),
        "signal": signal,
    }


def estimate_profit(
    crop_name: str,
    acres: float,
    soil_score: int,
    disease_risk: int,
    price_adjustment: int,
    cost_per_acre: int,
) -> pd.DataFrame:
    crop = next((item for item in CROPS if item.name == crop_name), CROPS[0])
    soil_factor = 0.75 + soil_score / 200
    disease_factor = 1 - disease_risk / 250
    expected_yield = crop.base_yield_ton_per_acre * acres * soil_factor * disease_factor
    price = crop.price_per_ton * (1 + price_adjustment / 100)
    revenue = expected_yield * price
    cost = acres * cost_per_acre
    profit = revenue - cost

    return pd.DataFrame(
        [
            {"Scenario": "Low", "Yield tons": expected_yield * 0.82, "Revenue": revenue * 0.82, "Profit": profit * 0.72},
            {"Scenario": "Expected", "Yield tons": expected_yield, "Revenue": revenue, "Profit": profit},
            {"Scenario": "High", "Yield tons": expected_yield * 1.16, "Revenue": revenue * 1.16, "Profit": profit * 1.24},
        ]
    )


def answer_farm_question(question: str, top_crop: str, inputs: dict[str, float | str]) -> str:
    q = question.lower()
    if not q.strip():
        return "Enter a field question to get a targeted recommendation."

    if any(word in q for word in ("crop", "grow", "plant", "sow")):
        return (
            f"Your current field profile points first to {top_crop}. The strongest deciding factors are "
            f"{inputs['soil_type']} soil, pH {inputs['ph']}, rainfall near {inputs['rainfall']} mm, "
            f"and {inputs['irrigation'].lower()} irrigation."
        )
    if any(word in q for word in ("water", "irrigation", "moisture", "drip")):
        return (
            "Prioritize soil moisture over a fixed calendar. Irrigate early morning, reduce the cycle if rain is "
            "expected, and split heavy irrigation on clay soil to avoid runoff."
        )
    if any(word in q for word in ("fertilizer", "npk", "nitrogen", "phosphorus", "potassium")):
        low_items = []
        if float(inputs["nitrogen"]) < 55:
            low_items.append("nitrogen")
        if float(inputs["phosphorus"]) < 35:
            low_items.append("phosphorus")
        if float(inputs["potassium"]) < 35:
            low_items.append("potassium")
        if low_items:
            return f"Correct {', '.join(low_items)} first. Apply nutrients in splits and retest soil before large doses."
        return "NPK levels look workable. Focus on split applications, organic matter, and pH balance."
    if any(word in q for word in ("disease", "pest", "leaf", "spots", "yellow")):
        return (
            "Scout a W-shaped path through the field, inspect both young and old leaves, and act only when symptoms "
            "are spreading across plants. Uploading a leaf photo in Disease Triage can add a color-stress signal."
        )
    if any(word in q for word in ("profit", "price", "market", "income", "yield")):
        return (
            "Use the planner with conservative price and disease-risk settings. A crop with slightly lower yield can "
            "be the better choice when input cost, storage, and price volatility are lower."
        )
    return (
        f"For this field, start from {top_crop}, keep pH between 6.0 and 7.5 when possible, avoid water stress during "
        "flowering, and scout twice a week during rapid growth."
    )


def metric_card(label: str, value: str, helper: str) -> None:
    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{label}</div>
            <div class="metric-value">{value}</div>
            <div class="metric-helper">{helper}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


st.markdown(
    """
    <style>
    :root {
        --agri-green: #256d4f;
        --agri-mint: #d9f0e3;
        --agri-gold: #d59e31;
        --agri-ink: #203029;
        --agri-muted: #62736a;
        --agri-panel: #f7faf7;
        --agri-line: #d9e3dc;
    }

    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 2rem;
        max-width: 1400px;
    }

    h1, h2, h3 {
        color: var(--agri-ink);
        letter-spacing: 0;
    }

    .app-header {
        border-bottom: 1px solid var(--agri-line);
        padding-bottom: 1rem;
        margin-bottom: 1.2rem;
    }

    .app-title {
        color: var(--agri-ink);
        font-size: clamp(2rem, 4vw, 3.6rem);
        font-weight: 760;
        line-height: 1.05;
        margin: 0;
    }

    .app-subtitle {
        color: var(--agri-muted);
        font-size: 1rem;
        max-width: 860px;
        margin-top: .55rem;
    }

    .metric-card {
        background: var(--agri-panel);
        border: 1px solid var(--agri-line);
        border-radius: 8px;
        padding: .9rem 1rem;
        min-height: 116px;
    }

    .metric-label {
        color: var(--agri-muted);
        font-size: .78rem;
        text-transform: uppercase;
        font-weight: 700;
        letter-spacing: .04em;
    }

    .metric-value {
        color: var(--agri-ink);
        font-size: 1.55rem;
        font-weight: 760;
        margin-top: .25rem;
    }

    .metric-helper {
        color: var(--agri-muted);
        font-size: .88rem;
        margin-top: .35rem;
        line-height: 1.35;
    }

    .recommendation {
        border-left: 5px solid var(--agri-green);
        background: #f4fbf6;
        padding: 1rem 1.1rem;
        border-radius: 0 8px 8px 0;
        margin: .5rem 0 1rem;
    }

    .recommendation strong {
        color: var(--agri-green);
    }

    .risk-low {
        color: #226a4c;
        font-weight: 700;
    }

    .risk-medium {
        color: #9a6a12;
        font-weight: 700;
    }

    .risk-high {
        color: #a13f32;
        font-weight: 700;
    }

    div[data-testid="stMetricValue"] {
        color: var(--agri-ink);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


with st.sidebar:
    st.header("Field Profile")
    location = st.text_input("Farm location", value="Nashik, Maharashtra")
    acres = st.number_input("Farm area (acres)", min_value=0.1, max_value=500.0, value=5.0, step=0.5)
    soil_type = st.selectbox("Soil type", ["Loamy", "Sandy loam", "Clay", "Black", "Silty", "Sandy"], index=0)
    season = st.selectbox("Season", ["Kharif", "Rabi", "Annual", "All season"], index=0)
    irrigation = st.selectbox("Irrigation access", ["Reliable", "Limited", "Rainfed"], index=0)

    st.divider()
    st.header("Soil and Climate")
    ph = st.slider("Soil pH", 4.0, 9.0, 6.6, 0.1)
    nitrogen = st.slider("Nitrogen (kg/ha)", 0, 200, 72)
    phosphorus = st.slider("Phosphorus (kg/ha)", 0, 120, 42)
    potassium = st.slider("Potassium (kg/ha)", 0, 180, 64)
    temperature = st.slider("Average temperature (C)", 5, 45, 28)
    humidity = st.slider("Humidity (%)", 20, 100, 68)
    rainfall = st.slider("Season rainfall (mm)", 100, 2600, 820, 20)


field_inputs: dict[str, float | str] = {
    "location": location,
    "acres": acres,
    "soil_type": soil_type,
    "season": season,
    "irrigation": irrigation,
    "ph": ph,
    "nitrogen": nitrogen,
    "phosphorus": phosphorus,
    "potassium": potassium,
    "temperature": temperature,
    "humidity": humidity,
    "rainfall": rainfall,
}

recommendations = build_recommendations(field_inputs)
top = recommendations.iloc[0]
top_crop = str(top["Crop"])
fit_score = int(top["Fit score"])
avg_score = int(recommendations["Fit score"].head(5).mean())


st.markdown(
    f"""
    <div class="app-header">
        <h1 class="app-title">AgriSense AI</h1>
        <div class="app-subtitle">
            Local decision support for crop selection, water planning, plant health, and farm economics.
            Current field: {location}.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

summary_cols = st.columns(4)
with summary_cols[0]:
    metric_card("Best crop", top_crop, f"{fit_score}% field fit")
with summary_cols[1]:
    metric_card("Soil signal", f"pH {ph:.1f}", f"{soil_type} soil, {season} season")
with summary_cols[2]:
    metric_card("Water profile", irrigation, f"{rainfall} mm rainfall")
with summary_cols[3]:
    metric_card("Top-five fit", f"{avg_score}%", "Average recommendation strength")


tabs = st.tabs(["Crop Advisor", "Irrigation", "Disease Triage", "Yield Planner", "Ask AgriSense"])

with tabs[0]:
    left, right = st.columns([1.35, 0.9], gap="large")
    with left:
        st.subheader("Crop ranking")
        display_df = recommendations[["Crop", "Fit score", "Water need", "Market risk", "Why"]].copy()
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "Fit score": st.column_config.ProgressColumn("Fit score", min_value=0, max_value=100, format="%d%%"),
                "Why": st.column_config.TextColumn("Why", width="large"),
            },
        )

        chart_df = recommendations.head(7).set_index("Crop")[["Fit score"]]
        st.bar_chart(chart_df, use_container_width=True)

    with right:
        best_profile = next(item for item in CROPS if item.name == top_crop)
        st.markdown(
            f"""
            <div class="recommendation">
                <strong>{top_crop}</strong> is the current leading recommendation.
                {best_profile.notes}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("Recommended next actions")
        action_items = []
        if ph < best_profile.ph[0]:
            action_items.append("Raise pH gradually with lime after a soil test.")
        elif ph > best_profile.ph[1]:
            action_items.append("Use organic matter and acid-forming amendments where suitable.")
        if nitrogen < best_profile.nitrogen[0]:
            action_items.append("Plan a split nitrogen application.")
        if phosphorus < best_profile.phosphorus[0]:
            action_items.append("Improve phosphorus availability near the root zone.")
        if potassium < best_profile.potassium[0]:
            action_items.append("Correct potassium before flowering or grain fill.")
        if irrigation == "Rainfed" and best_profile.water_need == "High":
            action_items.append("Choose a lower water backup crop or secure irrigation before sowing.")
        if not action_items:
            action_items.append("Maintain current soil balance and scout weekly after establishment.")
        for item in action_items[:5]:
            st.markdown(f"- {item}")

with tabs[1]:
    left, right = st.columns([0.95, 1.05], gap="large")
    with left:
        st.subheader("Irrigation planner")
        irrigation_crop = st.selectbox("Crop", [item.name for item in CROPS], index=[item.name for item in CROPS].index(top_crop))
        crop_stage = st.selectbox(
            "Growth stage",
            ["Seedling", "Vegetative", "Flowering", "Fruiting / grain fill", "Maturity"],
            index=1,
        )
        soil_moisture = st.slider("Soil moisture (%)", 5, 100, 42)
        days_since_water = st.slider("Days since irrigation or rain", 0, 30, 5)
        expected_rainfall = st.slider("Rain expected in 3 days (mm)", 0, 200, 12)
        irrigation_plan = estimate_irrigation(
            irrigation_crop,
            crop_stage,
            acres,
            soil_moisture,
            days_since_water,
            expected_rainfall,
            temperature,
        )

    with right:
        st.subheader("Water decision")
        cols = st.columns(3)
        cols[0].metric("Water depth", f"{irrigation_plan['needed_mm']} mm")
        cols[1].metric("Total volume", f"{int(irrigation_plan['liters']):,} L")
        cols[2].metric("Soil moisture", f"{soil_moisture}%")
        st.success(str(irrigation_plan["action"]))

        risk_rows = []
        risk_rows.append({"Risk": "Heat stress", "Level": "High" if temperature >= 36 else "Medium" if temperature >= 32 else "Low"})
        risk_rows.append({"Risk": "Water stress", "Level": "High" if soil_moisture < 25 else "Medium" if soil_moisture < 45 else "Low"})
        risk_rows.append({"Risk": "Rain interruption", "Level": "High" if expected_rainfall >= 80 else "Medium" if expected_rainfall >= 30 else "Low"})
        risk_df = pd.DataFrame(risk_rows)
        st.dataframe(risk_df, hide_index=True, use_container_width=True)

with tabs[2]:
    left, right = st.columns([0.9, 1.1], gap="large")
    with left:
        st.subheader("Plant health")
        disease_crop = st.selectbox("Affected crop", sorted(DISEASE_KNOWLEDGE.keys()), index=sorted(DISEASE_KNOWLEDGE.keys()).index("Tomato"))
        symptoms = st.multiselect(
            "Symptoms",
            ["yellowing", "brown spots", "black spots", "leaf curling", "wilting", "holes", "white powder", "stunted growth", "root rot"],
            default=["yellowing"],
        )
        symptom_notes = st.text_area("Field notes", value="Yellowing started on older leaves after several cloudy days.", height=100)
        uploaded_leaf = st.file_uploader("Leaf image", type=["png", "jpg", "jpeg"])

    with right:
        diagnosis, confidence, actions = diagnose_symptoms(disease_crop, symptoms, symptom_notes)
        st.subheader("Triage result")
        cols = st.columns(2)
        cols[0].metric("Likely issue", diagnosis)
        cols[1].metric("Confidence", f"{confidence}%")
        for action in actions:
            st.markdown(f"- {action}")

        if uploaded_leaf is not None:
            image = Image.open(uploaded_leaf)
            st.image(image, caption="Uploaded leaf", use_container_width=True)
            signal = analyze_leaf_image(image)
            st.write("Image stress signal")
            metric_cols = st.columns(4)
            metric_cols[0].metric("Green", f"{signal['green']}%")
            metric_cols[1].metric("Yellow", f"{signal['yellow']}%")
            metric_cols[2].metric("Brown", f"{signal['brown']}%")
            metric_cols[3].metric("Stress", f"{signal['stress']}%")
            st.info(str(signal["signal"]))
        else:
            st.info("Image triage activates when a leaf photo is uploaded.")

with tabs[3]:
    left, right = st.columns([0.9, 1.1], gap="large")
    with left:
        st.subheader("Economics")
        planner_crop = st.selectbox("Planner crop", [item.name for item in CROPS], index=[item.name for item in CROPS].index(top_crop))
        soil_score = st.slider("Soil readiness score", 0, 100, fit_score)
        disease_risk = st.slider("Disease and pest risk", 0, 100, 24)
        price_adjustment = st.slider("Market price adjustment (%)", -40, 60, 0)
        default_cost = 28000 if planner_crop in {"Tomato", "Cotton", "Sugarcane"} else 18000
        cost_per_acre = st.number_input("Cost per acre", min_value=1000, max_value=250000, value=default_cost, step=1000)

    with right:
        plan_df = estimate_profit(planner_crop, acres, soil_score, disease_risk, price_adjustment, cost_per_acre)
        expected = plan_df.loc[plan_df["Scenario"] == "Expected"].iloc[0]
        st.subheader("Farm projection")
        cols = st.columns(3)
        cols[0].metric("Yield", f"{expected['Yield tons']:.2f} tons")
        cols[1].metric("Revenue", f"Rs {expected['Revenue']:,.0f}")
        cols[2].metric("Profit", f"Rs {expected['Profit']:,.0f}")
        st.bar_chart(plan_df.set_index("Scenario")[["Revenue", "Profit"]], use_container_width=True)
        st.dataframe(
            plan_df.assign(
                Revenue=plan_df["Revenue"].round(0).astype(int),
                Profit=plan_df["Profit"].round(0).astype(int),
                **{"Yield tons": plan_df["Yield tons"].round(2)},
            ),
            hide_index=True,
            use_container_width=True,
        )

with tabs[4]:
    st.subheader("Farm question")
    question = st.text_input("Question", value="What should I plant and how should I manage water this week?")
    response = answer_farm_question(question, top_crop, field_inputs)
    st.markdown(
        f"""
        <div class="recommendation">
            {response}
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        "Decision support only. Confirm pesticide, fertilizer, and irrigation decisions with local extension guidance."
    )

