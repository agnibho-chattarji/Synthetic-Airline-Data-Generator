# airops_synth/generators/weather.py
import pandas as pd
import numpy as np
import random
import uuid
from datetime import timedelta

def generate_weather_events(config, RNG):
    print("Generating root cause weather events...")
    
    hubs = config.hub_airports
    spokes = config.spoke_airports
    all_airports = hubs + spokes
    start_date = config.start
    num_days = config.days
    
    events = []
    
    for day_num in range(num_days):
        event_date = (start_date + timedelta(days=day_num)).date()
        
        for airport in all_airports:
            prob = config.major_weather_event_hub_prob if airport in hubs else config.major_weather_event_spoke_prob
            
            if RNG.random() < prob:
                event_type = RNG.choice(['BLIZZARD', 'THUNDERSTORM', 'HIGH_WIND'])
                # --- FIX: Cast minutes to int() so it's a normal int in the dict ---
                delay_impact = int(RNG.integers(10, 120))
                
                events.append({
                    'event_id': str(uuid.uuid4()),
                    'airport': airport,
                    'event_date': event_date,
                    'event_type': event_type,
                    'description': f"{event_type} at {airport}",
                    'delay_impact_mins': delay_impact
                })
                
    print(f"  Generated {len(events)} major weather events.")
    return events