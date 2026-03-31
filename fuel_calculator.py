import sqlite3
import os
import sys
import math

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuel.db")

# ── City coordinates for fallback distance estimation ─────
CITY_COORDS = {
    "Hyderabad"    : (17.3850, 78.4867),
    "Bangalore"    : (12.9716, 77.5946),
    "Mumbai"       : (19.0760, 72.8777),
    "Delhi"        : (28.6139, 77.2090),
    "Chennai"      : (13.0827, 80.2707),
    "Kolkata"      : (22.5726, 88.3639),
    "Pune"         : (18.5204, 73.8567),
    "Ahmedabad"    : (23.0225, 72.5714),
    "Jaipur"       : (26.9124, 75.7873),
    "Chandigarh"   : (30.7333, 76.7794),
    "Surat"        : (21.1702, 72.8311),
    "Nagpur"       : (21.1458, 79.0882),
    "Kochi"        : (9.9312,  76.2673),
    "Bhopal"       : (23.2599, 77.4126),
    "Lucknow"      : (26.8467, 80.9462),
    "Visakhapatnam": (17.6868, 83.2185),
    "Coimbatore"   : (11.0168, 76.9558),
    "Madurai"      : (9.9252,  78.1198),
    "Mysore"       : (12.2958, 76.6394),
    "Warangal"     : (17.9689, 79.5941),
    "Vijayawada"   : (16.5062, 80.6480),
    "Nashik"       : (19.9975, 73.7898),
    "Indore"       : (22.7196, 75.8577),
    "Patna"        : (25.5941, 85.1376),
    "Bhubaneswar"  : (20.2961, 85.8245),
    "Secunderabad" : (17.4399, 78.4983),
    "Karimnagar"   : (18.4386, 79.1288),
    "Nalgonda"     : (17.0575, 79.2677),
    "Nizamabad"    : (18.6725, 78.0941),
    "Kurnool"      : (15.8281, 78.0373),
    "Tirupati"     : (13.6288, 79.4192),
    "Hubli"        : (15.3647, 75.1240),
    "Mangalore"    : (12.9141, 74.8560),
    "Pondicherry"  : (11.9416, 79.8083),
    "Dhanbad"      : (23.7957, 86.4304),
    "Siliguri"     : (26.7271, 88.3953),
    "Agra"         : (27.1767, 78.0081),
}

def haversine_distance(city1, city2):
    """Calculate road-approximate distance between two cities in km."""
    if city1 not in CITY_COORDS or city2 not in CITY_COORDS:
        return 500  # default fallback

    lat1, lon1 = map(math.radians, CITY_COORDS[city1])
    lat2, lon2 = map(math.radians, CITY_COORDS[city2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a    = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
    c    = 2 * math.asin(math.sqrt(a))
    return round(c * 6371 * 1.3, 1)  # 1.3x straight-line to road distance

def get_pothole_multipliers(pothole_level):
    if pothole_level == "High":
        return 1.15, 0.85
    elif pothole_level == "Moderate":
        return 1.08, 0.92
    else:
        return 1.0, 1.0

def get_vehicle_mileage(vehicle_type, conn):
    cursor = conn.cursor()
    cursor.execute("""
        SELECT AVG(mileage_kmpl)
        FROM Vehicle_Details
        WHERE vehicle_type = ?
    """, (vehicle_type,))
    result = cursor.fetchone()
    return result[0] if result[0] else 20.0

def calculate_fuel(distance, mileage, avg_speed, pothole_level):
    fuel_mult, speed_mult = get_pothole_multipliers(pothole_level)
    fuel            = (distance / mileage) * fuel_mult
    effective_speed = avg_speed * speed_mult
    travel_time     = distance / effective_speed
    return round(fuel, 2), round(travel_time, 2)

def generate_fallback_routes(source, destination, vehicle_type, time_slot, mileage):
    """Generate 3 estimated routes when no DB entry exists."""
    base_distance = haversine_distance(source, destination)

    speed_map   = {"Peak": 27.5, "Normal": 47.5, "Off-Peak": 67.5}
    traffic_map = {"Peak": "High", "Normal": "Medium", "Off-Peak": "Low"}

    route_options = [
        ("National Highway", "Low",      1.00),
        ("State Highway",    "Moderate", 1.08),
        ("City Road",        "High",     1.18),
    ]

    avg_spd = speed_map[time_slot]
    traffic = traffic_map[time_slot]
    results = []

    for i, (road_quality, pothole_level, dist_mult) in enumerate(route_options):
        distance   = round(base_distance * dist_mult, 1)
        fuel, time = calculate_fuel(distance, mileage, avg_spd, pothole_level)
        results.append({
            "route_id"      : -(i + 1),
            "source"        : source,
            "destination"   : destination,
            "distance_km"   : distance,
            "road_quality"  : road_quality,
            "pothole_level" : pothole_level,
            "avg_speed_kmph": avg_spd,
            "traffic_level" : traffic,
            "fuel_litres"   : fuel,
            "travel_time_hr": time,
            "time_slot"     : time_slot,
            "vehicle_type"  : vehicle_type,
            "mileage_kmpl"  : round(mileage, 2),
            "is_estimated"  : True
        })

    return results

def estimate_all_routes(source, destination, vehicle_type, time_slot, conn):
    cursor = conn.cursor()

    cursor.execute("""
        SELECT r.route_id, r.source_location, r.destination_location,
               r.distance_km, r.road_quality, r.pothole_level,
               t.average_speed_kmph, t.traffic_level
        FROM Routes r
        JOIN Traffic_Data t ON r.route_id = t.route_id
        WHERE r.source_location = ?
          AND r.destination_location = ?
          AND t.time_slot = ?
    """, (source, destination, time_slot))

    rows    = cursor.fetchall()
    mileage = get_vehicle_mileage(vehicle_type, conn)

    # ── Fallback: estimate routes if not in DB ────────────
    if not rows:
        fallback = generate_fallback_routes(source, destination, vehicle_type, time_slot, mileage)
        return fallback, round(mileage, 2)

    results = []
    for row in rows:
        route_id, src, dst, distance, road_quality, pothole_level, avg_speed, traffic_level = row
        fuel, travel_time = calculate_fuel(distance, mileage, avg_speed, pothole_level)

        results.append({
            "route_id"      : route_id,
            "source"        : src,
            "destination"   : dst,
            "distance_km"   : distance,
            "road_quality"  : road_quality,
            "pothole_level" : pothole_level,
            "avg_speed_kmph": avg_speed,
            "traffic_level" : traffic_level,
            "fuel_litres"   : fuel,
            "travel_time_hr": travel_time,
            "time_slot"     : time_slot,
            "vehicle_type"  : vehicle_type,
            "mileage_kmpl"  : round(mileage, 2),
            "is_estimated"  : False
        })

    return results, round(mileage, 2)

if __name__ == "__main__":
    conn = sqlite3.connect(DB_PATH)
    results, mileage = estimate_all_routes(
        source       = "Hyderabad",
        destination  = "Bangalore",
        vehicle_type = "4W",
        time_slot    = "Peak",
        conn         = conn
    )
    print(f"Vehicle avg mileage: {mileage} kmpl")
    for r in results:
        print(r)
    conn.close()
