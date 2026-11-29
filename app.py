import math
import streamlit as st

st.set_page_config(page_title="BMI Calculator", layout="wide")

st.markdown(
    """
<style>
    .stApp { background-color: #FFFFFF; color: #000000; font-family: Arial, sans-serif; }
    .block-container { max-width: 960px; padding-top: 1.5rem; }
    .bmi-title { color: #003366; font-size: 32px; font-weight: 700; margin-bottom: 10px; }
    .bmi-banner {
        background-color: #456B94; color: #FFFFFF; padding: 9px 16px;
        display: flex; align-items: center; justify-content: center; gap: 12px;
        font-size: 16px; margin-bottom: 16px;
    }
    .bmi-banner-icon {
        width: 24px; height: 24px; background: #FFFFFF; border-radius: 50%;
        display: inline-flex; align-items: center; justify-content: center;
        color: #456B94; font-size: 13px; font-weight: bold;
    }
    .result-bar {
        background-color: #557E2E; color: #FFFFFF; padding: 8px 14px;
        font-size: 20px; font-weight: 500; margin-bottom: 10px;
    }
    .bmi-headline { font-size: 22px; margin: 6px 0 4px 0; color: #000000; }
    .bmi-stats { font-size: 16px; line-height: 1.7; color: #000000; padding-left: 20px; }

    .stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: none; }
    .stTabs [data-baseweb="tab"] {
        background-color: #456B94; color: #FFFFFF; font-weight: 700;
        padding: 8px 16px; border-radius: 0px;
    }
    .stTabs [aria-selected="true"] {
        background-color: #EEEEEE !important; color: #000000 !important;
        border: 1px solid #CCCCCC; border-bottom: none;
    }
    .stTabs [data-baseweb="tab-highlight"] { display: none; }
    .stTabs [data-baseweb="tab-panel"] {
        background-color: #EEEEEE; border: 1px solid #CCCCCC;
        padding: 18px;
    }

    div[data-testid="stButton"] button[kind="primary"] {
        background-color: #557E2E; color: #FFFFFF; border: none;
        border-radius: 2px; font-weight: 700; font-size: 16px; padding: 8px 22px;
    }
    div[data-testid="stButton"] button[kind="primary"]:hover { background-color: #466B24; }
    div[data-testid="stButton"] button[kind="secondary"] {
        background-color: #ABABAB; color: #FFFFFF; border: none;
        border-radius: 2px; font-size: 16px; padding: 8px 18px;
    }
    div[data-testid="stButton"] button[kind="secondary"]:hover { background-color: #949494; }
</style>
""",
    unsafe_allow_html=True,
)

GAUGE_SEGMENTS = [
    (12.0, 16.0, 180.0, 160.0, "#9E2525"),
    (16.0, 17.0, 160.0, 153.0, "#C47D7D"),
    (17.0, 18.5, 153.0, 142.0, "#EED84A"),
    (18.5, 25.0, 142.0, 102.0, "#3B7A3B"),
    (25.0, 30.0, 102.0, 74.0,  "#F2DC4A"),
    (30.0, 35.0, 74.0,  46.0,  "#C48383"),
    (35.0, 40.0, 46.0,  18.0,  "#A62C2C"),
    (40.0, 46.0, 18.0,  0.0,   "#701414"),
]


def fmt_num(val, decimals=1):
    return f"{val:.{decimals}f}".rstrip("0").rstrip(".")


def classify_bmi(bmi):
    if bmi < 16:
        return "Severe Thinness", "#9E2525"
    elif bmi < 17:
        return "Moderate Thinness", "#B35656"
    elif bmi < 18.5:
        return "Mild Thinness", "#C49E00"
    elif bmi < 25:
        return "Normal", "#3B7A3B"
    elif bmi < 30:
        return "Overweight", "#C99A00"
    elif bmi < 35:
        return "Obese Class I", "#B35656"
    elif bmi < 40:
        return "Obese Class II", "#A62C2C"
    return "Obese Class III", "#701414"


def bmi_to_angle(bmi):
    if bmi <= GAUGE_SEGMENTS[0][0]:
        return 180.0
    if bmi >= GAUGE_SEGMENTS[-1][1]:
        return 0.0
    for lo, hi, a_start, a_end, _ in GAUGE_SEGMENTS:
        if lo <= bmi <= hi:
            return a_start + ((bmi - lo) / (hi - lo)) * (a_end - a_start)
    return 90.0


def build_gauge_svg(bmi):
    cx, cy, r_out, r_in = 210, 195, 140, 88
    parts = ['<svg viewBox="0 0 420 220" width="100%" style="max-width:420px;display:block;">']

    for _lo, _hi, a1, a2, color in GAUGE_SEGMENTS:
        r1, r2 = math.radians(a1), math.radians(a2)
        ox1, oy1 = cx + r_out * math.cos(r1), cy - r_out * math.sin(r1)
        ox2, oy2 = cx + r_out * math.cos(r2), cy - r_out * math.sin(r2)
        ix2, iy2 = cx + r_in * math.cos(r2), cy - r_in * math.sin(r2)
        ix1, iy1 = cx + r_in * math.cos(r1), cy - r_in * math.sin(r1)
        d = (
            f"M {ox1:.1f} {oy1:.1f} "
            f"A {r_out} {r_out} 0 0 1 {ox2:.1f} {oy2:.1f} "
            f"L {ix2:.1f} {iy2:.1f} "
            f"A {r_in} {r_in} 0 0 0 {ix1:.1f} {iy1:.1f} Z"
        )
        parts.append(f'<path d="{d}" fill="{color}" />')

    ticks = [("16", 160), ("17", 153), ("18.5", 142), ("25", 102), ("30", 74), ("35", 46), ("40", 18)]
    for label, deg in ticks:
        rad = math.radians(deg)
        tx, ty = cx + 118 * math.cos(rad), cy - 118 * math.sin(rad)
        rot = 90 - deg
        parts.append(
            f'<text x="{tx:.1f}" y="{ty:.1f}" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="11" font-weight="bold" fill="#000" stroke="#FFF" stroke-width="3" '
            f'paint-order="stroke" transform="rotate({rot:.1f},{tx:.1f},{ty:.1f})">{label}</text>'
        )

    outer = [("Underweight", 161), ("Normal", 122), ("Overweight", 88), ("Obesity", 37)]
    for label, deg in outer:
        rad = math.radians(deg)
        lx, ly = cx + 155 * math.cos(rad), cy - 155 * math.sin(rad)
        rot = 90 - deg
        parts.append(
            f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="14" fill="#000" transform="rotate({rot:.1f},{lx:.1f},{ly:.1f})">{label}</text>'
        )

    ang = bmi_to_angle(bmi)
    rad = math.radians(ang)
    tip_r = r_in - 3
    sx, sy = cx + (tip_r - 14) * math.cos(rad), cy - (tip_r - 14) * math.sin(rad)
    parts.append(f'<line x1="{cx}" y1="{cy}" x2="{sx:.1f}" y2="{sy:.1f}" stroke="#666" stroke-width="2.5" />')
    parts.append(
        f'<text x="{cx}" y="{cy - 34}" text-anchor="middle" font-size="27" '
        f'font-weight="bold" fill="#000">BMI = {bmi:.1f}</text>'
    )

    tx, ty = cx + tip_r * math.cos(rad), cy - tip_r * math.sin(rad)
    bx, by = cx + (tip_r - 18) * math.cos(rad), cy - (tip_r - 18) * math.sin(rad)
    perp = rad + math.pi / 2.0
    p1x, p1y = bx + 7 * math.cos(perp), by - 7 * math.sin(perp)
    p2x, p2y = bx - 7 * math.cos(perp), by + 7 * math.sin(perp)
    parts.append(f'<polygon points="{tx:.1f},{ty:.1f} {p1x:.1f},{p1y:.1f} {p2x:.1f},{p2y:.1f}" fill="#000" />')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="5.5" fill="#777" />')
    parts.append("</svg>")
    return "".join(parts)


st.markdown('<div class="bmi-title">BMI Calculator</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="bmi-banner"><span class="bmi-banner-icon">&#9660;</span>'
    '<span>Modify the values and click the Calculate button to use</span></div>',
    unsafe_allow_html=True,
)

if "result" not in st.session_state:
    st.session_state.result = (25, "Male", 1.80, 65.0, "Metric")

left_col, right_col = st.columns([1.05, 1.2], gap="large")

with left_col:
    tab_metric, tab_us, tab_other = st.tabs(["Metric Units", "US Units", "Other Units"])

    with tab_metric:
        m_age = st.number_input("Age (ages: 2 - 120)", min_value=2, max_value=120, value=25, key="m_age")
        m_gender = st.radio("Gender", ["Male", "Female"], horizontal=True, key="m_gen")
        m_cm = st.number_input("Height (cm)", min_value=30.0, max_value=280.0, value=180.0, step=1.0, key="m_cm")
        m_kg = st.number_input("Weight (kg)", min_value=5.0, max_value=400.0, value=65.0, step=0.5, key="m_kg")
        c1, c2 = st.columns([1.3, 1])
        if c1.button("Calculate  ▶", type="primary", key="m_calc"):
            st.session_state.result = (m_age, m_gender, m_cm / 100.0, m_kg, "Metric")
        if c2.button("Clear", type="secondary", key="m_clear"):
            st.session_state.result = (25, "Male", 1.80, 65.0, "Metric")
            st.rerun()

    with tab_us:
        u_age = st.number_input("Age (ages: 2 - 120)", min_value=2, max_value=120, value=25, key="u_age")
        u_gender = st.radio("Gender", ["Male", "Female"], horizontal=True, key="u_gen")
        fc1, fc2 = st.columns(2)
        u_ft = fc1.number_input("Height (feet)", min_value=1, max_value=9, value=5, key="u_ft")
        u_in = fc2.number_input("Height (inches)", min_value=0.0, max_value=11.9, value=10.0, key="u_in")
        u_lbs = st.number_input("Weight (pounds)", min_value=10.0, max_value=900.0, value=160.0, key="u_lbs")
        c1, c2 = st.columns([1.3, 1])
        if c1.button("Calculate  ▶", type="primary", key="u_calc"):
            st.session_state.result = (u_age, u_gender, (u_ft * 12 + u_in) * 0.0254, u_lbs * 0.45359237, "US")
        if c2.button("Clear", type="secondary", key="u_clear"):
            st.session_state.result = (25, "Male", 1.80, 65.0, "Metric")
            st.rerun()

    with tab_other:
        o_age = st.number_input("Age (ages: 2 - 120)", min_value=2, max_value=120, value=25, key="o_age")
        o_gender = st.radio("Gender", ["Male", "Female"], horizontal=True, key="o_gen")
        hc1, hc2 = st.columns([1.3, 1])
        o_h = hc1.number_input("Height", min_value=0.1, value=1.80, key="o_h")
        o_hu = hc2.selectbox("Unit", ["meters", "cm", "feet", "inches"], key="o_hu")
        wc1, wc2 = st.columns([1.3, 1])
        o_w = wc1.number_input("Weight", min_value=1.0, value=65.0, key="o_w")
        o_wu = wc2.selectbox("Unit", ["kg", "pounds"], key="o_wu")
        c1, c2 = st.columns([1.3, 1])
        if c1.button("Calculate  ▶", type="primary", key="o_calc"):
            hf = {"meters": 1.0, "cm": 0.01, "feet": 0.3048, "inches": 0.0254}[o_hu]
            wf = {"kg": 1.0, "pounds": 0.45359237}[o_wu]
            st.session_state.result = (o_age, o_gender, o_h * hf, o_w * wf, "Other")
        if c2.button("Clear", type="secondary", key="o_clear"):
            st.session_state.result = (25, "Male", 1.80, 65.0, "Metric")
            st.rerun()

with right_col:
    age, gender, h_m, w_kg, mode = st.session_state.result
    bmi = w_kg / (h_m ** 2)
    bmi_prime = bmi / 25.0
    ponderal = w_kg / (h_m ** 3)
    category, cat_color = classify_bmi(bmi)

    min_kg, max_kg = 18.5 * (h_m ** 2), 25.0 * (h_m ** 2)
    if mode == "US":
        healthy_w = f"{fmt_num(min_kg / 0.45359237)} lbs - {fmt_num(max_kg / 0.45359237)} lbs"
    else:
        healthy_w = f"{fmt_num(min_kg)} kg - {fmt_num(max_kg)} kg"

    st.markdown('<div class="result-bar">Result</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="bmi-headline"><b>BMI = {bmi:.1f} kg/m&sup2;</b> &nbsp;'
        f'(<span style="color:{cat_color};font-weight:700;">{category}</span>)</div>',
        unsafe_allow_html=True,
    )
    st.markdown(build_gauge_svg(bmi), unsafe_allow_html=True)
    st.markdown(
        f"""
        <ul class="bmi-stats">
            <li>Healthy BMI range: 18.5 kg/m&sup2; - 25 kg/m&sup2;</li>
            <li>Healthy weight for the height: {healthy_w}</li>
            <li>BMI Prime: {fmt_num(bmi_prime, 2)}</li>
            <li>Ponderal Index: {ponderal:.1f} kg/m&sup3;</li>
        </ul>
        """,
        unsafe_allow_html=True,
    )

    report = (
        f"BMI Calculator Report\n"
        f"Age: {int(age)} | Gender: {gender}\n"
        f"BMI: {bmi:.1f} kg/m^2 ({category})\n"
        f"Healthy weight: {healthy_w}\n"
        f"BMI Prime: {fmt_num(bmi_prime, 2)}\n"
        f"Ponderal Index: {ponderal:.1f} kg/m^3\n"
    )
    st.download_button("Save Result (.txt)", data=report, file_name="bmi_result.txt")
