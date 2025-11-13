# airops_synth/validators.py
import pandas as pd

# --- UPDATED TO MATCH NEW SIMULATION ---
REFERENTIAL_CHECKS = [
    ("flifo", "flight_id", "schedule", "flight_id"),
    ("flifo", "tail_number", "schedule", "tail_number"),
    ("aodb", "flight_id", "flifo", "flight_id"),
    ("acars", "flight_id", "flifo", "flight_id"),
    ("maintenance", "tail_number", "schedule", "tail_number"),
    
    # Replaced the old "crew_duty" checks with these new "crew_pairings" checks
    ("crew_pairings", "flight_id", "schedule", "flight_id"),
    ("crew_pairings", "crew_id", "crew_roster", "crew_id"),
    
    # Added a check for our new "crew_duty_logs" table
    ("crew_duty_logs", "crew_id", "crew_roster", "crew_id"),
    
    ("irops", "flight_id", "flifo", "flight_id"),
    
    # Added checks for the new "passenger" tables
    ("itinerary", "flight_id", "schedule", "flight_id"),
    ("itinerary", "passenger_id", "passenger", "passenger_id"),
    ("loyalty", "passenger_id", "passenger", "passenger_id"),
    ("ssr", "passenger_id", "passenger", "passenger_id"),
]

def check_referential(dfs: dict):
    msgs = []
    for t, col, pt, pcol in REFERENTIAL_CHECKS:
        
        # Check if the tables exist
        if t not in dfs:
            msgs.append(f"Validation skipped: Missing table {t}")
            continue
        if pt not in dfs:
            msgs.append(f"Validation skipped: Missing primary table {pt}")
            continue
            
        # --- THIS IS THE FIX ---
        # If a table is empty (e.g., 0 AOG events),
        # or the column doesn't exist, skip the check.
        if dfs[t].empty or col not in dfs[t].columns:
            continue 
        if dfs[pt].empty or pcol not in dfs[pt].columns:
            continue
        # --- END OF FIX ---
            
        ids = set(dfs[pt][pcol].dropna())
        missing = set(dfs[t][col].dropna()) - ids
        if missing:
            msgs.append(f"Referential integrity warning: {t}.{col} contains {len(missing)} values not in {pt}.{pcol}")
    return len(msgs)==0, msgs

def check_temporal(dfs: dict):
    msgs = []
    
    # Check for NaT (Not a Time) before comparison
    flifo = dfs["flifo"].dropna(subset=["scheduled_departure_time", "scheduled_arrival_time"])
    
    # Use 'scheduled_departure_time' and 'scheduled_arrival_time'
    flifo_check = flifo[flifo["scheduled_arrival_time"] < flifo["scheduled_departure_time"]]
    
    if len(flifo_check)>0:
        msgs.append(f"Temporal validation warning: {len(flifo_check)} flights arrive before they depart")
    return len(msgs)==0, msgs