import cohere
import os
import sys

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Load Cohere API key from environment variable only. Do not commit keys in source.
COHERE_API_KEY = os.getenv("COHERE_API_KEY")

def generate_explanation(best_route, all_routes, vehicle_type, time_slot):
    try:
        if not COHERE_API_KEY:
            raise ValueError("COHERE_API_KEY not set. Set it in environment variable COHERE_API_KEY before running.")

        co = cohere.Client(COHERE_API_KEY)

        other_fuels = [r["fuel_litres"] for r in all_routes
                       if r["route_id"] != best_route["route_id"]]
        avg_other  = round(sum(other_fuels) / len(other_fuels), 2) if other_fuels else best_route["fuel_litres"]
        fuel_saved = round(avg_other - best_route["fuel_litres"], 2)
        worst_fuel = max([r["fuel_litres"] for r in all_routes])
        best_time  = min([r["travel_time_hr"] for r in all_routes])

        vehicle_label = "car" if vehicle_type == "4W" else "bike/scooter"

        prompt = f"""
You are FuelBot 🤖 — a friendly, smart, and detailed fuel optimization assistant for Indian roads.
You speak like a knowledgeable friend, not a robot. Be warm, engaging, and thorough.

A user is traveling from {best_route['source']} to {best_route['destination']}
using a {vehicle_label} during {time_slot} hours.

Here are ALL the route options considered:
{chr(10).join([
    f"- Route {i+1}: {r['road_quality']} | {r['distance_km']} km | Pothole: {r['pothole_level']} | Traffic: {r['traffic_level']} | Speed: {r['avg_speed_kmph']} kmph | Fuel: {r['fuel_litres']} L | Time: {r['travel_time_hr']} hrs"
    for i, r in enumerate(all_routes)
])}

The RECOMMENDED best route:
- Road Type      : {best_route['road_quality']}
- Distance       : {best_route['distance_km']} 
- Pothole Level  : {best_route['pothole_level']}
- Traffic Level  : {best_route['traffic_level']}
- Average Speed  : {best_route['avg_speed_kmph']} kmph
- Fuel Required  : {best_route['fuel_litres']} litres
- Travel Time    : {best_route['travel_time_hr']} hours
- Vehicle Mileage: {best_route['mileage_kmpl']} kmpl
- Fuel saved vs other routes: {fuel_saved} litres
- Worst route would use: {worst_fuel} litres

Write a detailed, friendly, bot-style explanation with the following sections:

1. 👋 Greeting + quick summary of the journey
2. 🏆 Why this route is the best choice (compare with other routes, mention fuel savings)
3. 🛣️ Road & Traffic Analysis (explain how road quality, potholes, and traffic affect fuel)
4. ⛽ Fuel Breakdown (explain the fuel calculation in simple terms)
5. ⏱️ Time Analysis (is this the fastest? any tradeoff between time and fuel?)
6. 💡 5 Personalized driving tips for this specific route and vehicle type
7. 🌿 Environmental impact (how much CO2 is saved vs the worst route)
8. ✅ Final Verdict in one confident sentence

Use emojis, be conversational, and write at least 200 words. Do NOT use bullet points inside sections — write in flowing paragraphs.
"""

        response = co.generate(
            model      = "command",
            prompt     = prompt,
            max_tokens = 600,
            temperature= 0.75
        )

        return response.generations[0].text.strip()

    except Exception as e:
        # Detailed fallback if API fails
        other_fuels = [r["fuel_litres"] for r in all_routes
                       if r["route_id"] != best_route["route_id"]]
        avg_other  = round(sum(other_fuels) / len(other_fuels), 2) if other_fuels else best_route["fuel_litres"]
        fuel_saved = round(avg_other - best_route["fuel_litres"], 2)
        co2_saved  = round(fuel_saved * 2.31, 2)
        vehicle_label = "car" if vehicle_type == "4W" else "bike/scooter"

        return f"""
👋 Hey there! FuelBot here — let me walk you through your journey from **{best_route['source']}** to **{best_route['destination']}**!

🏆 **Why This Route Wins**
Out of all the routes analyzed, the **{best_route['road_quality']}** route comes out on top as the most fuel-efficient option. By choosing this route, you're saving approximately **{fuel_saved} litres** of fuel compared to the average of other available routes. That's real money back in your pocket!

🛣️ **Road & Traffic Analysis**
This route has **{best_route['pothole_level'].lower()} pothole levels**, which is great news for your {vehicle_label}. Potholes force you to brake and accelerate repeatedly, which can increase fuel consumption by up to 15%. The traffic during {time_slot} hours is **{best_route['traffic_level'].lower()}**, and with an average speed of **{best_route['avg_speed_kmph']} kmph**, your engine stays in an efficient range.

⛽ **Fuel Breakdown**
With your {vehicle_label}'s mileage of **{best_route['mileage_kmpl']} kmpl** over a distance of **{best_route['distance_km']} km**, the base fuel estimate comes to around {round(best_route['distance_km'] / best_route['mileage_kmpl'], 2)} litres. Accounting for road conditions and traffic, the final estimate is **{best_route['fuel_litres']} litres**.

⏱️ **Time Analysis**
Your estimated travel time is **{best_route['travel_time_hr']} hours**. This route gives you the best balance between speed and fuel efficiency — not the absolute fastest, but definitely the smartest choice overall.

💡 **5 Driving Tips for This Route**PS C:\Users\DELL\Desktop\fuel_optimizer (1)> cd "C:\Users\DELL\Desktop\fuel_optimizer (1)\fuel_optimizer"
PS C:\Users\DELL\Desktop\fuel_optimizer (1)\fuel_optimizer> git status
On branch main
Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
        modified:   genai_explainer.py

no changes added to commit (use "git add" and/or "git commit -a")
PS C:\Users\DELL\Desktop\fuel_optimizer (1)\fuel_optimizer> git add genai_explainer.py
warning: in the working copy of 'genai_explainer.py', LF will be replaced by CRLF the next time Git touches it
PS C:\Users\DELL\Desktop\fuel_optimizer (1)\fuel_optimizer> git commit -m "Update genai_explainer.py for push"
[main 488a4c6] Update genai_explainer.py for push
 1 file changed, 1 insertion(+), 1 deletion(-)
PS C:\Users\DELL\Desktop\fuel_optimizer (1)\fuel_optimizer> git status
On branch main
nothing to commit, working tree clean
PS C:\Users\DELL\Desktop\fuel_optimizer (1)\fuel_optimizer> 
1. Maintain a steady speed between **45–60 kmph** for best mileage on this road type.
2. Avoid sudden braking — anticipate traffic signals and slow down gradually.
3. Keep your tyre pressure optimal — under-inflated tyres reduce mileage by up to 3%.
4. Turn off AC when passing through open highway stretches to save 8–10% fuel.
5. During {time_slot} hours, try to keep your RPM below 2500 for smooth, efficient driving.

🌿 **Environmental Impact**
By choosing this route over the least efficient option, you're saving approximately **{co2_saved} kg of CO2** emissions. Every smart trip contributes to cleaner air!

✅ **Final Verdict**
The **{best_route['road_quality']}** route is your best bet — fuel-smart, time-efficient, and road-friendly for your {vehicle_label}. Safe travels! 🚗💨
"""


if __name__ == "__main__":
    sample_best = {
        "source"        : "Hyderabad",
        "destination"   : "Bangalore",
        "distance_km"   : 570,
        "road_quality"  : "National Highway",
        "pothole_level" : "Low",
        "traffic_level" : "High",
        "avg_speed_kmph": 28.5,
        "fuel_litres"   : 26.1,
        "travel_time_hr": 20.0,
        "mileage_kmpl"  : 21.8,
        "route_id"      : 4
    }
    explanation = generate_explanation(sample_best, [sample_best], "4W", "Peak")
    print("AI Explanation:")
    print(explanation)
