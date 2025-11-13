# airops_synth/generators/maintenance.py
import pandas as pd
import numpy as np
import random
import uuid
from datetime import timedelta

def generate_maintenance_events(config, rotations_df, RNG):
    print("Generating root cause AOG events...")
    
    start_date = config.start
    num_days = config.days
    
    all_aircraft = rotations_df['tail_number'].unique()
    
    events = []
    
    for day_num in range(num_days):
        event_date = (start_date + timedelta(days=day_num)).date()
        
        for tail in all_aircraft:
            if RNG.random() < config.aog_incident_probability:
                events.append({
                    'maint_event_id': str(uuid.uuid4()),
                    'tail_number': tail,
                    'event_date': event_date,
                    'type': 'AOG',
                    'description': 'Aircraft on Ground - Unscheduled Maintenance'
                })
                
    print(f"  Generated {len(events)} AOG events.")
    return events