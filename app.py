from flask import Flask, request, jsonify
import sqlite3
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from fuel_calculator import estimate_all_routes
from route_ranker    import rank_routes, get_best_route
from genai_explainer import generate_explanation
from database        import get_connection, init_db

app = Flask(__name__)

# ── Initialize DB on startup ──────────────────────────────
if not os.path.exists("fuel.db"):
    init_db()

# ─────────────────────────────────────────────────────────
# GET /routes
# ─────────────────────────────────────────────────────────
@app.route("/routes", methods=["GET"])
def get_routes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT source_location, destination_location
        FROM Routes ORDER BY source_location
    """)
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{"source": r[0], "destination": r[1]} for r in rows])

# ─────────────────────────────────────────────────────────
# GET /cities
# ─────────────────────────────────────────────────────────
@app.route("/cities", methods=["GET"])
def get_cities():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT DISTINCT source_location FROM Routes
        UNION
        SELECT DISTINCT destination_location FROM Routes
        ORDER BY source_location
    """)
    rows = cursor.fetchall()
    conn.close()
    return jsonify([r[0] for r in rows])

# ─────────────────────────────────────────────────────────
# GET /vehicles
# ─────────────────────────────────────────────────────────
@app.route("/vehicles", methods=["GET"])
def get_vehicles():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT vehicle_type, ROUND(AVG(mileage_kmpl), 2), COUNT(*)
        FROM Vehicle_Details
        GROUP BY vehicle_type
    """)
    rows = cursor.fetchall()
    conn.close()
    return jsonify([
        {"vehicle_type": r[0], "avg_mileage_kmpl": r[1], "total_models": r[2]}
        for r in rows
    ])

# ─────────────────────────────────────────────────────────
# GET /traffic/<route_id>
# ─────────────────────────────────────────────────────────
@app.route("/traffic/<int:route_id>", methods=["GET"])
def get_traffic(route_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT time_slot, average_speed_kmph, traffic_level
        FROM Traffic_Data WHERE route_id = ?
    """, (route_id,))
    rows = cursor.fetchall()
    conn.close()
    return jsonify([
        {"time_slot": r[0], "avg_speed_kmph": r[1], "traffic_level": r[2]}
        for r in rows
    ])

# ─────────────────────────────────────────────────────────
# Helper: Save ALL routes to DB, skip duplicates
# ─────────────────────────────────────────────────────────
def save_results_to_db(conn, ranked_routes, vehicle_type, time_slot, explanation):
    cursor = conn.cursor()

    for route in ranked_routes:
        route_id = route["route_id"]

        # Skip estimated routes (negative IDs — not in DB)
        if route_id <= 0:
            continue

        # ── Fuel_Estimation: skip if already exists ───────
        cursor.execute("""
            SELECT id FROM Fuel_Estimation
            WHERE route_id = ? AND vehicle_type = ? AND time_slot = ?
        """, (route_id, vehicle_type, time_slot))

        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO Fuel_Estimation
                    (route_id, vehicle_type, time_slot,
                     estimated_travel_time, estimated_fuel_consumption)
                VALUES (?, ?, ?, ?, ?)
            """, (
                route_id,
                vehicle_type,
                time_slot,
                route["travel_time_hr"],
                route["fuel_litres"]
            ))

        # ── Recommendations: skip if already exists ───────
        cursor.execute("""
            SELECT id FROM Recommendations
            WHERE route_id = ? AND vehicle_type = ? AND time_slot = ?
        """, (route_id, vehicle_type, time_slot))

        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO Recommendations
                    (route_id, vehicle_type, time_slot, fuel_score,
                     time_score, optimization_rank, explanation_text)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                route_id,
                vehicle_type,
                time_slot,
                route.get("fuel_score", 0),
                route.get("time_score", 0),
                route["optimization_rank"],
                explanation if route["optimization_rank"] == 1 else None
            ))

    conn.commit()

# ─────────────────────────────────────────────────────────
# POST /recommend
# ─────────────────────────────────────────────────────────
@app.route("/recommend", methods=["POST"])
def recommend():
    data         = request.get_json()
    source       = data.get("source")
    destination  = data.get("destination")
    vehicle_type = data.get("vehicle_type")
    time_slot    = data.get("time_slot")

    if not all([source, destination, vehicle_type, time_slot]):
        return jsonify({"error": "Missing required fields"}), 400

    conn = get_connection()
    routes, mileage = estimate_all_routes(
        source, destination, vehicle_type, time_slot, conn
    )

    if not routes:
        conn.close()
        return jsonify({"error": f"No routes found from {source} to {destination}"}), 404

    ranked_routes = rank_routes(routes)
    best_route    = get_best_route(ranked_routes)
    explanation   = generate_explanation(best_route, ranked_routes, vehicle_type, time_slot)
    best_route["ai_explanation"] = explanation

    # Save ALL ranked routes to DB
    save_results_to_db(conn, ranked_routes, vehicle_type, time_slot, explanation)
    conn.close()

    return jsonify({
        "source"      : source,
        "destination" : destination,
        "vehicle_type": vehicle_type,
        "time_slot"   : time_slot,
        "mileage_kmpl": mileage,
        "total_routes": len(ranked_routes),
        "best_route"  : best_route,
        "all_routes"  : ranked_routes
    })

# ─────────────────────────────────────────────────────────
# GET /history — last 50 searches
# ─────────────────────────────────────────────────────────
@app.route("/history", methods=["GET"])
def get_history():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            r.source_location,
            r.destination_location,
            r.road_quality,
            r.distance_km,
            rec.vehicle_type,
            rec.time_slot,
            rec.fuel_score,
            rec.time_score,
            rec.optimization_rank,
            fe.estimated_fuel_consumption,
            fe.estimated_travel_time,
            rec.explanation_text
        FROM Recommendations rec
        JOIN Routes r          ON rec.route_id = r.route_id
        JOIN Fuel_Estimation fe
            ON  fe.route_id    = rec.route_id
            AND fe.vehicle_type = rec.vehicle_type
            AND fe.time_slot    = rec.time_slot
        ORDER BY rec.id DESC
        LIMIT 50
    """)
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{
        "source"         : r[0],
        "destination"    : r[1],
        "road_quality"   : r[2],
        "distance_km"    : r[3],
        "vehicle_type"   : r[4],
        "time_slot"      : r[5],
        "fuel_score"     : r[6],
        "time_score"     : r[7],
        "rank"           : r[8],
        "fuel_litres"    : r[9],
        "travel_time_hrs": r[10],
        "explanation"    : r[11]
    } for r in rows])

# ─────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 Starting Fuel Optimizer API...")
    print("📍 Running at http://127.0.0.1:5000")
    app.run(debug=True, port=5000)
