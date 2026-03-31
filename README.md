# ⛽ Smart Fuel Management & Route Optimization System

A full-stack AI-powered web application that recommends the most fuel-efficient route for a given vehicle, source, destination, and travel time — with a natural language explanation powered by **Cohere AI**.

---

## 📌 Project Overview

This system helps users in India make smarter travel decisions by:
- Comparing multiple routes between cities
- Calculating estimated fuel consumption per route
- Ranking routes by a balanced fuel + time score
- Generating a human-readable AI explanation for the best route
- Supporting both 2-Wheeler and 4-Wheeler vehicles

---

## 🏗️ Architecture

```
Frontend (Streamlit)
      ↕ HTTP Requests
Backend (Flask REST API)
      ↕ SQL Queries
Database (SQLite - fuel.db)
```

---

## 🗂️ Project Structure

```
fuel_optimizer/
│
├── app.py                  # Flask backend — all API endpoints
├── frontend.py             # Streamlit UI
├── fuel_calculator.py      # Fuel & travel time calculations
├── route_ranker.py         # Route scoring and ranking logic
├── genai_explainer.py      # Cohere AI explanation generator
├── database.py             # SQLite connection and DB initialization
│
├── cleaning.ipynb          # Data cleaning notebook (Jupyter)
├── vehicle.csv             # Raw vehicle dataset (15,000 records)
├── vehicles_clean.csv      # Cleaned vehicle dataset
│
├── fuel.db                 # SQLite database (auto-generated)
├── .env                    # API keys (not pushed to GitHub)
├── .gitignore
└── README.md
```

---

## 🛢️ Database Tables

| Table | Description |
|---|---|
| `Vehicle_Details` | Cleaned vehicle data — brand, model, mileage, type |
| `Routes` | Source-destination pairs with distance and road quality |
| `Traffic_Data` | Traffic speed data per route and time slot |
| `Fuel_Estimation` | Calculated fuel and travel time per route |
| `Recommendations` | Ranked route recommendations with scores |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/cities` | Returns all available city names |
| GET | `/routes` | Returns all source-destination route pairs |
| GET | `/vehicles` | Returns vehicle types with average mileage |
| GET | `/traffic/<route_id>` | Returns traffic data for a specific route |
| POST | `/recommend` | Main endpoint — returns best route recommendation |
| GET | `/history` | Returns last 50 route searches |

### POST `/recommend` — Request Body
```json
{
  "source": "Hyderabad",
  "destination": "Mumbai",
  "vehicle_type": "4W",
  "time_slot": "Peak"
}
```

### POST `/recommend` — Response
```json
{
  "source": "Hyderabad",
  "destination": "Mumbai",
  "vehicle_type": "4W",
  "time_slot": "Peak",
  "mileage_kmpl": 18.5,
  "total_routes": 3,
  "best_route": {
    "route_id": 1,
    "road_quality": "Highway",
    "distance_km": 710,
    "fuel_litres": 38.4,
    "travel_time_hr": 12.5,
    "traffic_level": "Medium",
    "pothole_level": "Low",
    "optimization_rank": 1,
    "ai_explanation": "The Highway route is recommended..."
  },
  "all_routes": [...]
}
```

---

## 🧹 Data Cleaning Process

Raw dataset: `vehicle.csv` — 15,000 rows, 11 columns

| Layer | Step | Code |
|---|---|---|
| 1 — Structure | Check shape and columns | `df.shape`, `df.head()` |
| 2 — Missing Values | Find nulls | `df.isnull().sum()` |
| 3 — Relevance | Remove EVs, select columns | `df[df['Is EV?'] == 'No']` |
| 4 — Data Types | Fix mileage string to float | `str.extract().astype(float)` |
| 5 — Completeness | Add 15 two-wheeler records | `pd.concat()` |
| 6 — Consistency | Classify 2W vs 4W | `.apply(get_vehicle_type)` |
| 7 — Formatting | Reset index, add vehicle_id | `reset_index()`, `to_csv()` |

Clean dataset: `vehicles_clean.csv` — ~12,015 rows, 6 columns

---

## 🤖 AI Component

This project uses the **Cohere `command` model** to generate natural language explanations for route recommendations.

**How it works:**
1. Flask calculates and ranks all routes
2. Best route data is sent to Cohere as a structured prompt
3. Cohere returns a human-readable explanation
4. Explanation is displayed in the Streamlit UI under **AI Explanation**

**Example output:**
> *"The Highway route is your best option — low traffic during off-peak hours means faster travel and better fuel efficiency for your 4-wheeler."*

---

## ⚙️ Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/harinireddy2812/Smart_Fuel_Management_and_route_optimization_system.git
cd Smart_Fuel_Management_and_route_optimization_system
```

### 2. Install Dependencies
```bash
pip install flask streamlit requests pandas cohere python-dotenv
```

### 3. Set Up Environment Variables
Create a `.env` file in the project root:
```
COHERE_API_KEY=your_cohere_api_key_here
```

### 4. Initialize the Database
```bash
python database.py
```

### 5. Run the Flask Backend
```bash
python app.py
```
Flask runs at: `http://127.0.0.1:5000`

### 6. Run the Streamlit Frontend
Open a new terminal:
```bash
python -m streamlit run frontend.py
```
Streamlit runs at: `http://localhost:8501`

---

## 🧰 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| Backend | Flask (Python) |
| Database | SQLite |
| Data Cleaning | Pandas, Jupyter Notebook |
| AI / NLP | Cohere API (`command` model) |
| HTTP Communication | Python `requests` library |
| Environment Variables | `python-dotenv` |

---

## 👥 Team

| Name | Contribution |
|---|---|
| Harini | Data cleaning, vehicle dataset, frontend UI |
| Pavani| Route ranking, fuel calculator logic |
| jhoshna | Flask API, database design, Cohere integration |

---

## 🚀 Future Improvements

- Real-time traffic integration via Google Maps API
- Live fuel price feed to show cost in ₹
- Interactive route map using Folium
- ML-based fuel prediction model
- Multi-stop journey support
- Mobile application (Android/iOS)
- User authentication and journey history
- Cloud deployment (Render + Streamlit Cloud)

---

## 📄 License

This project was built as part of an academic hackathon project.

---

> Built with ❤️ using Flask, Streamlit, SQLite, and Cohere AI
