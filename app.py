import streamlit as st
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import plotly.express as px
import pandas as pd
from urllib.parse import quote
from threat_engine import fetch_live_threats
from alert_dispatcher import send_whatsapp_auto, send_telegram_alert

st.set_page_config(
    page_title="GeoShield | Cyber & Travel Threat Intelligence",
    page_icon="🛡️",
    layout="wide"
)

st.markdown("""
    <style>
    .stApp { background-color: #0b0f19; color: #ffffff; }

    /* Subtitle / Caption Bright Contrast */
    div[data-testid="stCaptionContainer"] p {
        color: #e2e8f0 !important;
        font-size: 0.98rem !important;
    }

    /* Metric Cards High Contrast */
    div[data-testid="stMetric"] {
        background-color: #161b2e;
        padding: 16px;
        border-radius: 10px;
        border: 1px solid #38bdf8;
    }
    div[data-testid="stMetricLabel"] p,
    div[data-testid="stMetricLabel"] div {
        color: #93c5fd !important;
        font-size: 0.95rem !important;
        font-weight: 700 !important;
        opacity: 1 !important;
    }
    div[data-testid="stMetricValue"] div {
        color: #ffffff !important;
        font-size: 1.8rem !important;
        font-weight: 800 !important;
    }

    /* Tabs High Contrast Fix */
    button[data-baseweb="tab"] p,
    button[data-baseweb="tab"] div {
        color: #f1f5f9 !important;
        font-weight: 700 !important;
        font-size: 0.98rem !important;
        opacity: 1 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] p {
        color: #38bdf8 !important;
    }

    /* Alert / Info Box (Live Environmental Telemetry) High Contrast */
    div[data-testid="stAlert"] {
        background-color: #16213e !important;
        border: 1px solid #38bdf8 !important;
    }
    div[data-testid="stAlert"] p {
        color: #f8fafc !important;
        font-weight: 500 !important;
    }

    /* Download CSV Button Visibility Fix */
    div.stDownloadButton > button {
        background-color: #1e293b !important;
        color: #38bdf8 !important;
        border: 1px solid #38bdf8 !important;
        font-weight: 600 !important;
    }
    div.stDownloadButton > button:hover {
        background-color: #38bdf8 !important;
        color: #0b0f19 !important;
    }

    /* SOS & Historical Cards */
    .sos-panel {
        background-color: #2b0b0e;
        padding: 18px;
        border-radius: 10px;
        border: 2px solid #e63946;
        margin-top: 15px;
    }
    .hist-card {
        background-color: #14192b;
        padding: 16px;
        border-radius: 10px;
        border-left: 4px solid #f59e0b;
        margin-bottom: 12px;
        color: #f1f5f9;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🛡️ GeoShield — Live & Historical Threat Intelligence System")
st.caption("Real-Time Cyber-Physical OSINT Radar, Satellite Surveillance & Direct WhatsApp SOS Dispatch")

# ==========================================
# SIDEBAR
# ==========================================
st.sidebar.header("📍 Surveillance Radar")
with st.sidebar.form("search_form"):
    city_input = st.text_input("Enter City (e.g., Mumbai, Nagpur, Delhi):", value="Mumbai")
    scan_radius_km = st.slider("Surveillance Radius (km):", 10, 100, 35)
    map_style = st.selectbox("Map View Mode:", ["🛰️ Satellite View (HD)", "🗺️ Street Map"], index=0)
    submitted = st.form_submit_button("Run Threat Analysis 🛰️")

st.sidebar.markdown("---")
st.sidebar.header("📲 Direct WhatsApp SOS Setup")
st.sidebar.caption("Enter recipient WhatsApp number (requires active WhatsApp Web session for auto-send)")

wa_phone = st.sidebar.text_input("WhatsApp Number (+91...):", value="+91")
tg_token = st.sidebar.text_input("Telegram Bot Token (Optional):", type="password")
tg_chat_id = st.sidebar.text_input("Telegram Chat ID (Optional):")

if "active_city" not in st.session_state:
    st.session_state.active_city = "Mumbai"
    st.session_state.active_radius = 35
    st.session_state.active_map_style = "🛰️ Satellite View (HD)"

if submitted and city_input.strip():
    st.session_state.active_city = city_input.strip()
    st.session_state.active_radius = scan_radius_km
    st.session_state.active_map_style = map_style

target_city = st.session_state.active_city
target_radius = st.session_state.active_radius
active_map_style = st.session_state.active_map_style

@st.cache_data(show_spinner=False)
def resolve_city_coords(name):
    try:
        geolocator = Nominatim(user_agent=f"geoshield_v6_{name.lower().replace(' ', '_')}")
        loc = geolocator.geocode(name, timeout=10)
        return (loc.latitude, loc.longitude, loc.address) if loc else (None, None, None)
    except Exception:
        return (None, None, None)

lat, lon, address = resolve_city_coords(target_city)

if lat is None:
    st.error(f"Could not locate '{target_city}'. Please check spelling.")
    st.stop()

query_key = f"{target_city.lower()}_{target_radius}"
if "last_executed_key" not in st.session_state or st.session_state.last_executed_key != query_key:
    with st.spinner(f"Scanning Live OSINT & Historical Archives for {target_city.title()}..."):
        threats, risk_score, weather_status, historical_records = fetch_live_threats(target_city, lat, lon, target_radius)
        st.session_state.current_threats = threats
        st.session_state.current_score = risk_score
        st.session_state.current_weather = weather_status
        st.session_state.current_history = historical_records
        st.session_state.last_executed_key = query_key

threats = st.session_state.current_threats
risk_score = st.session_state.current_score
weather_status = st.session_state.current_weather
historical_records = st.session_state.current_history

def build_surveillance_map(center_lat, center_lon, zoom=12):
    if "Satellite" in active_map_style:
        m = folium.Map(
            location=[center_lat, center_lon],
            zoom_start=zoom,
            tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            attr="Esri Satellite Imagery"
        )
        folium.TileLayer(
            tiles="https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}",
            attr="Esri Labels",
            name="Place Labels",
            overlay=True
        ).add_to(m)
    else:
        m = folium.Map(location=[center_lat, center_lon], zoom_start=zoom, tiles="OpenStreetMap")
    return m

# ==========================================
# TABS
# ==========================================
tab_radar, tab_history, tab_route = st.tabs([
    "🛰️ Live Cyber & Physical Radar",
    f"📜 Historical Attack Archive ({len(historical_records)})",
    "🛣️ Travel Route Safety Analyzer"
])

with tab_radar:
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Monitored Location", target_city.title())
    with col2:
        badge = "CRITICAL THREAT" if risk_score >= 65 else ("ELEVATED RISK" if risk_score >= 35 else "SECURE / LOW RISK")
        st.metric("Live Threat Index", f"{risk_score} / 100", delta=badge, delta_color="inverse")
    with col3:
        st.metric("Live Signals", len(threats))
    with col4:
        st.metric("Past Case Files", len(historical_records))

    st.info(f"**Live Environmental Telemetry:** {weather_status}")

    col_map, col_info = st.columns([2.0, 1.3])

    with col_map:
        st.subheader(f"🛰️ Satellite & Tactical Grid: {target_city.title()}")
        threat_map = build_surveillance_map(lat, lon, zoom=12)

        folium.Circle(
            location=[lat, lon],
            radius=target_radius * 1000,
            color="#00d4ff",
            weight=2,
            fill=True,
            fill_opacity=0.06,
            popup=f"Radar Perimeter: {target_radius} km"
        ).add_to(threat_map)

        folium.Marker(
            [lat, lon],
            popup=f"<b>Command Center:</b> {target_city.title()}",
            icon=folium.Icon(color="blue", icon="shield")
        ).add_to(threat_map)

        for item in threats:
            folium.Circle(
                location=[item["lat"], item["lon"]],
                radius=950,
                color=item["color"],
                fill=True,
                fill_color=item["color"],
                fill_opacity=0.55,
                weight=2,
                popup=f"<b>[LIVE] {item['severity']}</b><br>{item['title']}"
            ).add_to(threat_map)

        for rec in historical_records:
            for spot in rec.get("hotspots", []):
                folium.Marker(
                    [spot["lat"], spot["lon"]],
                    popup=f"<b>📜 HISTORICAL SITE ({rec['date']}):</b><br>{spot['name']}<br><i>{rec['title']}</i>",
                    icon=folium.Icon(color="orange", icon="exclamation-sign")
                ).add_to(threat_map)

        st_folium(threat_map, width=740, height=460, returned_objects=[])
        st.caption("🔵 Blue Shield: Center | 🔴/🟣 Circles: Live OSINT Alerts | 🟢 Green: Safe/Mitigated | 🟠 Orange Pins: Historical Sites")

    with col_info:
        st.subheader("📰 Live Cyber & OSINT Feed")
        for idx, item in enumerate(threats, 1):
            with st.expander(f"{item['severity']} #{idx} — [{item['keyword']}]"):
                st.write(f"**Headline:** {item['title']}")
                st.caption(f"Source: {item['source']}")
                if item.get("url") and item["url"] != "#":
                    st.markdown(f"[Open Source Report]({item['url']})")

        df_export = pd.DataFrame(threats)[["severity", "keyword", "title", "source", "score"]]
        csv_data = df_export.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Download Live Intel Report (CSV)",
            data=csv_data,
            file_name=f"GeoShield_{target_city}_Intel.csv",
            mime="text/csv"
        )

    st.markdown("---")
    col_chart, col_advisory = st.columns([1.3, 1.7])

    with col_chart:
        st.subheader("📊 Live Signal Breakdown")
        severities = [t["severity"].split(" ", 1)[-1] for t in threats]
        fig = px.histogram(
            x=severities,
            color=severities,
            labels={"x": "Threat Category", "y": "Signal Count"},
            color_discrete_map={
                "Critical Threat": "#e63946",
                "Cyber Threat": "#ff6b35",
                "Civil Warning": "#f4a261",
                "Caution": "#e9c46a",
                "Resolved / Mitigated": "#2a9d8f",
                "Safe": "#2a9d8f",
                "Informational": "#38bdf8"
            }
        )
        fig.update_layout(
            paper_bgcolor="#161b2e",
            plot_bgcolor="#161b2e",
            font=dict(color="#f8fafc"),
            height=260,
            showlegend=False,
            margin=dict(l=20, r=20, t=20, b=20)
        )
        st.plotly_chart(fig, use_container_width=True)

    with col_advisory:
        st.subheader("🛡️ AI Security & Cyber Advisory")
        if risk_score >= 65:
            st.error("⚠️ CRITICAL ADVISORY: High cyber or physical threat signals detected. Avoid restricted sectors.")
        elif risk_score >= 35:
            st.warning("⚠️ ELEVATED CAUTION: Active cyber fraud reports, protests, or local disruptions detected.")
        else:
            st.success("✅ NORMAL STATUS: No major live cyber outbreaks or physical threats detected.")

        top_issue = threats[0]["title"] if threats else "No active threats"
        st.write(f"**Primary Signal:** {top_issue}")
        st.markdown("• **India Cyber Crime Helpline:** Dial `1930` | **Police/Emergency:** Dial `112`")

    if risk_score >= 65:
        st.markdown("""
            <div class="sos-panel">
                <h4 style="color: #ff4d5a; margin:0;">🚨 CRITICAL THREAT THRESHOLD EXCEEDED (>65) — DIRECT WHATSAPP SOS</h4>
                <p style="color: #f1faee; margin-top:6px; margin-bottom:0;">
                    Enter a WhatsApp number in the sidebar and dispatch an immediate emergency alert.
                </p>
            </div>
        """, unsafe_allow_html=True)

        st.write("")
        col_btn1, col_btn2 = st.columns(2)
        with col_btn1:
            if st.button("Auto-Send WhatsApp Alert 🚀", type="primary"):
                with st.spinner("Launching WhatsApp Web to auto-send alert in ~12 seconds..."):
                    ok_wa, msg_wa = send_whatsapp_auto(wa_phone, target_city, risk_score, top_issue)
                    if ok_wa:
                        st.success(f"✅ {msg_wa}")
                    else:
                        st.warning(msg_wa)

                if tg_token and tg_chat_id:
                    ok_tg, msg_tg = send_telegram_alert(tg_token, tg_chat_id, target_city, risk_score, top_issue)
                    if ok_tg:
                        st.success(f"✅ {msg_tg}")
                    else:
                        st.warning(msg_tg)

        with col_btn2:
            clean_num = wa_phone.replace("+", "").replace("-", "").replace(" ", "")
            wa_text = quote(f"🚨 GEOSHIELD SOS ALERT 🚨\nLocation: {target_city.upper()}\nThreat Index: {risk_score}/100\nAlert: {top_issue}")
            wa_direct_url = f"https://wa.me/{clean_num}?text={wa_text}" if len(clean_num) >= 10 else f"https://wa.me/?text={wa_text}"
            st.link_button("📲 Open Direct WhatsApp Chat (1-Click)", wa_direct_url)

# ==========================================
# TAB 2: HISTORICAL ATTACK & CYBER DOSSIER
# ==========================================
with tab_history:
    st.subheader(f"📜 Historical Security & Cyber Incident Dossier: {target_city.title()}")
    if historical_records:
        for rec in historical_records:
            st.markdown(f"""
                <div class="hist-card">
                    <h4 style="color: #fbbf24; margin-bottom: 6px;">📌 {rec['title']} ({rec['date']})</h4>
                    <p style="margin: 4px 0;"><b>Category:</b> {rec['category']}</p>
                    <p style="margin: 4px 0;"><b>Perpetrators / Threat Actor:</b> {rec['perpetrators']}</p>
                    <p style="margin: 4px 0;"><b>Targeted Locations / Systems:</b> {rec['targets']}</p>
                    <p style="margin: 4px 0;"><b>Casualties & Impact:</b> {rec['impact']}</p>
                    <p style="margin-top: 8px; color: #cbd5e1;"><b>Intelligence Summary:</b> {rec['summary']}</p>
                </div>
            """, unsafe_allow_html=True)
    else:
        st.info(f"No documented historical terror/cyber case files stored yet for {target_city.title()}. Try searching Mumbai, Delhi, Pune, Bengaluru, Hyderabad, Nagpur, or Chandrapur.")

# ==========================================
# TAB 3: ROUTE SAFETY ANALYZER
# ==========================================
with tab_route:
    st.subheader("🛣️ Inter-City Travel Route Risk Check")
    c_src, c_dst = st.columns(2)
    with c_src:
        src_city = st.text_input("From City:", value="Nagpur")
    with c_dst:
        dst_city = st.text_input("To City:", value="Mumbai")

    if st.button("Analyze Route Safety 🧭"):
        s_lat, s_lon, _ = resolve_city_coords(src_city)
        d_lat, d_lon, _ = resolve_city_coords(dst_city)

        if s_lat and d_lat:
            dist_km = round(geodesic((s_lat, s_lon), (d_lat, d_lon)).km, 1)
            _, s_score, _, _ = fetch_live_threats(src_city, s_lat, s_lon, 25)
            _, d_score, _, _ = fetch_live_threats(dst_city, d_lat, d_lon, 25)

            r1, r2, r3 = st.columns(3)
            r1.metric("Aerial Distance", f"{dist_km} km")
            r2.metric(f"{src_city.title()} Risk", f"{s_score} / 100")
            r3.metric(f"{dst_city.title()} Risk", f"{d_score} / 100")

            mid_lat, mid_lon = (s_lat + d_lat) / 2, (s_lon + d_lon) / 2
            route_map = build_surveillance_map(mid_lat, mid_lon, zoom=6)
            folium.Marker([s_lat, s_lon], popup=f"Start: {src_city} (Risk: {s_score})", icon=folium.Icon(color="green")).add_to(route_map)
            folium.Marker([d_lat, d_lon], popup=f"Destination: {dst_city} (Risk: {d_score})", icon=folium.Icon(color="red" if d_score >= 65 else "blue")).add_to(route_map)
            folium.PolyLine([[s_lat, s_lon], [d_lat, d_lon]], color="#00d4ff", weight=4, opacity=0.85).add_to(route_map)
            st_folium(route_map, width=900, height=400, returned_objects=[])
        else:
            st.error("Could not locate one of the cities. Check spelling.")