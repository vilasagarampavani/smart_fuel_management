import streamlit as st
import requests
import pandas as pd

API_URL = "http://127.0.0.1:5000"

st.set_page_config(
    page_title = "Smart Fuel Optimizer",
    page_icon  = "⛽",
    layout     = "wide"
)

# ── Header ────────────────────────────────────────────────
st.title("⛽ Smart Fuel Management & Route Optimization")
st.markdown("Find the most **fuel-efficient route** for your vehicle across Indian roads.")
st.markdown("---")

# ── Fetch cities ──────────────────────────────────────────
@st.cache
def fetch_cities():
    try:
        res = requests.get(f"{API_URL}/cities")
        return res.json()
    except:
        return []

cities = fetch_cities()

if not cities:
    st.error("❌ Cannot connect to Flask API. Please run app.py first!")
    st.stop()

# ── Input Form ────────────────────────────────────────────
st.subheader("🗺️ Plan Your Journey")

col1, col2 = st.columns(2)

with col1:
    source = st.selectbox("📍 Source City", cities, index=0)

with col2:
    destination_options = [c for c in cities if c != source]
    destination = st.selectbox("🏁 Destination City", destination_options, index=0)

col3, col4 = st.columns(2)

with col3:
    vehicle_type = st.radio(
        "🚗 Vehicle Type",
        options     = ["4W", "2W"],
        format_func = lambda x: "🚗 4-Wheeler (Car)" if x == "4W" else "🛵 2-Wheeler (Bike/Scooter)"
    )

with col4:
    time_slot = st.radio(
        "🕐 Travel Time",
        options     = ["Peak", "Normal", "Off-Peak"],
        format_func = lambda x: {
            "Peak"    : "🔴 Peak Hours (20-35 kmph)",
            "Normal"  : "🟡 Normal Hours (40-55 kmph)",
            "Off-Peak": "🟢 Off-Peak Hours (60-75 kmph)"
        }[x]
    )

st.markdown("---")

# ── Search Button ─────────────────────────────────────────
if st.button("🔍 Find Best Route"):

    if source == destination:
        st.error("⚠️ Source and destination cannot be the same!")
    else:
        with st.spinner("Analyzing routes and calculating fuel..."):
            try:
                response = requests.post(f"{API_URL}/recommend", json={
                    "source"      : source,
                    "destination" : destination,
                    "vehicle_type": vehicle_type,
                    "time_slot"   : time_slot
                })

                if response.status_code == 200:
                    data       = response.json()
                    best       = data["best_route"]
                    all_routes = data["all_routes"]
                    mileage    = data["mileage_kmpl"]

                    # ── Estimated route notice ─────────────
                    if best.get("is_estimated"):
                        st.warning("📊 This route is not in our database — showing **AI-estimated results** based on GPS coordinates and road conditions.")

                    # ── Summary Cards ──────────────────────
                    st.subheader("📊 Journey Summary")
                    m1, m2, m3, m4 = st.columns(4)

                    m1.metric("📍 Route",        f"{source} → {destination}")
                    m2.metric("⛽ Fuel Required", f"{best['fuel_litres']} L")
                    m3.metric("⏱️ Travel Time",   f"{best['travel_time_hr']} hrs")
                    m4.metric("🚗 Avg Mileage",   f"{mileage} kmpl")

                    st.markdown("---")

                    # ── Best Route Banner ──────────────────
                    st.subheader("🏆 Recommended Route")

                    traffic_color = {
                        "Low"   : "🟢",
                        "Medium": "🟡",
                        "High"  : "🔴"
                    }.get(best["traffic_level"], "⚪")

                    pothole_color = {
                        "Low"     : "🟢",
                        "Moderate": "🟡",
                        "High"    : "🔴"
                    }.get(best["pothole_level"], "⚪")

                    st.success(f"""
**{best['recommendation']}**

📏 Distance: **{best['distance_km']} km**  
🛣️ Road Type: **{best['road_quality']}**  
{pothole_color} Pothole Level: **{best['pothole_level']}**  
{traffic_color} Traffic Level: **{best['traffic_level']}**  
🚀 Avg Speed: **{best['avg_speed_kmph']} kmph**  
⛽ Fuel: **{best['fuel_litres']} litres**  
⏱️ Time: **{best['travel_time_hr']} hours**
                    """)

                    st.markdown("---")

                    # ── Route Comparison Table ─────────────
                    st.subheader("📋 Route Comparison")

                    table_data = []
                    for r in all_routes:
                        table_data.append({
                            "Rank"          : f"#{r['optimization_rank']}",
                            "Road Type"     : r["road_quality"],
                            "Distance (km)" : r["distance_km"],
                            "Pothole"       : r["pothole_level"],
                            "Traffic"       : r["traffic_level"],
                            "Speed (kmph)"  : r["avg_speed_kmph"],
                            "Fuel (L)"      : r["fuel_litres"],
                            "Time (hrs)"    : r["travel_time_hr"],
                            "Balanced Score": r["balanced_score"],
                            "Verdict"       : r["recommendation"]
                        })

                    df = pd.DataFrame(table_data)
                    st.dataframe(df)

                    st.markdown("---")

                    # ── AI Explanation ─────────────────────
                    st.subheader("🤖 AI Explanation (Powered by Cohere)")
                    st.info(best.get("ai_explanation", "No explanation available."))

                    st.markdown("---")

                    # ── Fuel Saving Tips ───────────────────
                    st.subheader("💡 Quick Fuel Saving Tips")
                    col_a, col_b, col_c = st.columns(3)
                    col_a.info("🚀 Maintain steady speed between 45-60 kmph for best mileage")
                    col_b.info("🛑 Avoid sudden braking — anticipate stops early")
                    col_c.info("🌡️ Use AC sparingly — it increases fuel consumption by 10%")

                else:
                    st.error(f"❌ Error: {response.json().get('error', 'Unknown error')}")

            except requests.exceptions.ConnectionError:
                st.error("❌ Cannot connect to Flask API. Make sure app.py is running!")

# ── Footer ────────────────────────────────────────────────
st.markdown("---")
st.caption("⛽ Smart Fuel Management System | HCL Hackathon 2025 | Team: Code Titans")
