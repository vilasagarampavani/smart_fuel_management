import sys
import os

sys.path.append(os.path.dirname(os.path.abspath(__file__)))  # FIX: single dirname (file is in root)

def normalize(values):
    min_v = min(values)
    max_v = max(values)
    if max_v == min_v:
        return [1.0 for _ in values]
    return [(v - min_v) / (max_v - min_v) for v in values]

def rank_routes(routes):
    if not routes:
        return []

    if len(routes) == 1:
        route = routes[0]
        route["fuel_score"]        = 1.0
        route["time_score"]        = 1.0
        route["balanced_score"]    = 1.0
        route["optimization_rank"] = 1
        route["recommendation"]    = "Optimal Route"
        return routes

    fuels = [r["fuel_litres"]    for r in routes]
    times = [r["travel_time_hr"] for r in routes]

    norm_fuel = normalize(fuels)
    norm_time = normalize(times)

    for i, route in enumerate(routes):
        # Lower fuel = better, so invert normalized score
        route["fuel_score"]     = round(1 - norm_fuel[i], 4)
        route["time_score"]     = round(1 - norm_time[i], 4)
        route["balanced_score"] = round(
            0.5 * route["fuel_score"] + 0.5 * route["time_score"], 4
        )

    # Sort by balanced score descending
    routes_sorted = sorted(routes, key=lambda x: x["balanced_score"], reverse=True)

    for i, route in enumerate(routes_sorted):
        route["optimization_rank"] = i + 1
        if i == 0:
            route["recommendation"] = "✅ Best Overall (Balanced)"
        elif route["fuel_score"] == max(r["fuel_score"] for r in routes):
            route["recommendation"] = "🟢 Least Fuel"
        elif route["time_score"] == max(r["time_score"] for r in routes):
            route["recommendation"] = "⚡ Fastest Route"
        else:
            route["recommendation"] = f"Option {i + 1}"

    return routes_sorted

def get_best_route(ranked_routes):
    return ranked_routes[0] if ranked_routes else None

if __name__ == "__main__":
    sample = [
        {"route_id": 1, "fuel_litres": 25.0, "travel_time_hr": 8.5,
         "road_quality": "National Highway", "pothole_level": "Low",
         "traffic_level": "High", "distance_km": 570},
        {"route_id": 2, "fuel_litres": 28.0, "travel_time_hr": 7.0,
         "road_quality": "State Highway", "pothole_level": "Moderate",
         "traffic_level": "Medium", "distance_km": 570},
    ]
    ranked = rank_routes(sample)
    for r in ranked:
        print(f"Rank {r['optimization_rank']}: Fuel={r['fuel_litres']}L "
              f"Time={r['travel_time_hr']}hr "
              f"Balanced={r['balanced_score']} → {r['recommendation']}")