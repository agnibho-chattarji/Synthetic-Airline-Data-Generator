# airops_synth/generators/crew.py
import pandas as pd
import numpy as np
import random
import uuid
from datetime import timedelta

# --- THIS IS YOUR ORIGINAL FUNCTION ---
def gen_crew(RNG, crew_per_role, airports):
    """
    Generates crew roster
    """
    crew = []
    for role, num in crew_per_role.items():
        for i in range(num):
            crew.append({
                "crew_id": f"{role.upper()[0]}{i:04d}",
                "base": RNG.choice(airports),
                "role": role,
            })
    return pd.DataFrame(crew)

# --- THIS IS THE NEW FUNCTION ---
def generate_crew_duty_logs(config, flifo_df, crew_roster_df):
    """
    Generates the *actual* crew duty logs based on the FLIFO simulation.
    This creates the violations from your document as a *consequence* of delays.
    """
    print("Generating crew duty logs (consequences of FLIFO)...")
    
    max_duty = config.max_duty_hours
    min_rest = config.min_rest_hours
    
    flifo_df = flifo_df[flifo_df['flight_status'] != 'Cancelled'].sort_values(by='actual_departure_time')
    
    duty_logs = []
    crew_last_duty_end = {} 

    for crew_id, flights in flifo_df.groupby('crew_id'):
        
        duty_period_id = 0
        flights_in_period = []
        
        for _, flight in flights.iterrows():
            if not flights_in_period:
                duty_period_id += 1
                flights_in_period = [flight]
            else:
                last_flight_arr = flights_in_period[-1]['actual_arrival_time']
                this_flight_dep = flight['actual_departure_time']
                
                if pd.isna(last_flight_arr) or pd.isna(this_flight_dep):
                    continue 
                
                if (this_flight_dep - last_flight_arr).total_seconds() / 3600 > (min_rest - 1):
                    log = _log_duty_period(crew_id, f"{crew_id}-{duty_period_id}", flights_in_period, crew_last_duty_end, max_duty, min_rest)
                    duty_logs.append(log)
                    if 'duty_end_time' in log:
                        crew_last_duty_end[crew_id] = log['duty_end_time']
                    
                    duty_period_id += 1
                    flights_in_period = [flight]
                else:
                    flights_in_period.append(flight)
        
        if flights_in_period:
            log = _log_duty_period(crew_id, f"{crew_id}-{duty_period_id}", flights_in_period, crew_last_duty_end, max_duty, min_rest)
            duty_logs.append(log)
            if 'duty_end_time' in log:
                 crew_last_duty_end[crew_id] = log['duty_end_time']
    
    # Filter out empty dicts from bad data
    duty_logs = [d for d in duty_logs if d]
    print(f"  Generated {len(duty_logs)} crew duty log records.")
    return pd.DataFrame(duty_logs)


def _log_duty_period(crew_id, duty_id, flights, crew_last_duty_end, max_duty, min_rest):
    
    if pd.isna(flights[0]['actual_departure_time']) or pd.isna(flights[-1]['actual_arrival_time']):
        return {} # Return empty dict if data is bad

    duty_start = flights[0]['actual_departure_time'] - timedelta(minutes=60) 
    duty_end = flights[-1]['actual_arrival_time'] + timedelta(minutes=30)  
    
    duty_hours = (duty_end - duty_start).total_seconds() / 3600
    
    duty_violation = duty_hours > max_duty
    
    rest_violation = False
    rest_hours_before = 12.0 
    
    if crew_id in crew_last_duty_end:
        last_duty_end = crew_last_duty_end[crew_id]
        if pd.notna(last_duty_end) and pd.notna(duty_start):
            rest_hours_before = (duty_start - last_duty_end).total_seconds() / 3600
            if rest_hours_before < min_rest:
                rest_violation = True
            
    return {
        'duty_log_id': str(uuid.uuid4()),
        'duty_period_id': duty_id,
        'crew_id': crew_id,
        'duty_start_time': duty_start,
        'duty_end_time': duty_end,
        'total_duty_hours': round(duty_hours, 2),
        'rest_hours_before': round(rest_hours_before, 2),
        'duty_violation_flag': duty_violation, 
        'rest_violation_flag': rest_violation 
    }