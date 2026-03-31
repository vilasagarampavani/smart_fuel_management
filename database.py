import sqlite3
import pandas as pd
import os

DB_PATH  = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fuel.db")
DATA_DIR = os.path.dirname(os.path.abspath(__file__))  # FIX: CSVs are in root, not data/ subfolder

def get_connection():
    return sqlite3.connect(DB_PATH)

def create_tables():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.executescript("""
        DROP TABLE IF EXISTS Vehicle_Details;
        DROP TABLE IF EXISTS Routes;
        DROP TABLE IF EXISTS Traffic_Data;
        DROP TABLE IF EXISTS Fuel_Estimation;
        DROP TABLE IF EXISTS Recommendations;

        CREATE TABLE Vehicle_Details (
            vehicle_id   INTEGER PRIMARY KEY,
            brand        TEXT,
            model        TEXT,
            vehicle_type TEXT,
            fuel_type    TEXT,
            mileage_kmpl REAL
        );

        CREATE TABLE Routes (
            route_id             INTEGER PRIMARY KEY,
            source_location      TEXT,
            destination_location TEXT,
            distance_km          REAL,
            road_quality         TEXT,
            pothole_level        TEXT
        );

        CREATE TABLE Traffic_Data (
            traffic_id         INTEGER PRIMARY KEY,
            route_id           INTEGER,
            time_slot          TEXT,
            average_speed_kmph REAL,
            traffic_level      TEXT,
            FOREIGN KEY (route_id) REFERENCES Routes(route_id)
        );

        CREATE TABLE Fuel_Estimation (
            id                         INTEGER PRIMARY KEY AUTOINCREMENT,
            route_id                   INTEGER,
            vehicle_type               TEXT,
            time_slot                  TEXT,
            estimated_travel_time      REAL,
            estimated_fuel_consumption REAL,
            FOREIGN KEY (route_id) REFERENCES Routes(route_id)
        );

        CREATE TABLE Recommendations (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            route_id          INTEGER,
            vehicle_type      TEXT,
            time_slot         TEXT,
            fuel_score        REAL,
            time_score        REAL,
            optimization_rank INTEGER,
            explanation_text  TEXT,
            FOREIGN KEY (route_id) REFERENCES Routes(route_id)
        );
    """)
    conn.commit()
    conn.close()
    print("✅ Tables created successfully")

def load_data():
    conn = get_connection()

    vehicles_df = pd.read_csv(os.path.join(DATA_DIR, "vehicles_clean.csv"))
    vehicles_df.to_sql("Vehicle_Details", conn, if_exists="replace", index=False)
    print(f"✅ Loaded {len(vehicles_df)} vehicles")

    routes_df = pd.read_csv(os.path.join(DATA_DIR, "routes.csv"))
    routes_df.to_sql("Routes", conn, if_exists="replace", index=False)
    print(f"✅ Loaded {len(routes_df)} routes")

    traffic_df = pd.read_csv(os.path.join(DATA_DIR, "traffic.csv"))
    traffic_df.to_sql("Traffic_Data", conn, if_exists="replace", index=False)
    print(f"✅ Loaded {len(traffic_df)} traffic records")

    conn.commit()
    conn.close()

def init_db():
    create_tables()
    load_data()
    print("✅ Database initialized successfully!")

if __name__ == "__main__":
    init_db()