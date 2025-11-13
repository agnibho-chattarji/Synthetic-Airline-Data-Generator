# airops_synth/generators/aodb.py
import pandas as pd
import numpy as np
import random
import uuid
from datetime import timedelta

def generate_aodb_data(config, flifo_df, RNG):
    print("Generating AODB data (consequences of FLIFO)...")
    
    aodb_records = []
    
    airports = config.airports
    gates = {
        airport: [f"{RNG.choice(['A', 'B', 'C'])}{i:02d}" for i in range(1, 20)] 
        for airport in airports
    }
    
    # Simple gate assignment
    flifo_df['origin_gate'] = flifo_df['origin_airport'].apply(lambda x: RNG.choice(gates[x]))
    flifo_df['dest_gate'] = flifo_df['dest_airport'].apply(lambda x: RNG.choice(gates[x]))
    
    flifo_df = flifo_df.sort_values(by='scheduled_arrival_time')
    
    gate_schedule = {} 

    for _, flight in flifo_df.iterrows():
        
        arr_gate_key = (flight['dest_airport'], flight['dest_gate'])
        sched_arr = flight['scheduled_arrival_time']
        act_arr = flight['actual_arrival_time']
        
        if pd.isna(act_arr):
            continue 

        last_gate_avail_time = gate_schedule.get(arr_gate_key, act_arr)
        
        gate_conflict = act_arr < last_gate_avail_time
        
        if gate_conflict:
            tarmac_wait_mins = (last_gate_avail_time - act_arr).total_seconds() / 60
            act_arr = last_gate_avail_time 
            
            aodb_records.append({
                'aodb_event_id': str(uuid.uuid4()),
                'flight_id': flight['flight_id'],
                'airport': flight['dest_airport'],
                'gate': flight['dest_gate'],
                'event_type': 'Gate Occupancy Overrun',
                'timestamp': flight['scheduled_arrival_time'],
                'details': f"Gate occupied. Tarmac wait: {tarmac_wait_mins:.0f} mins"
            })

        gate_schedule[arr_gate_key] = act_arr + timedelta(minutes=15)
        
        dep_gate_key = (flight['origin_airport'], flight['origin_gate'])
        act_dep = flight['actual_departure_time']
        
        if pd.notna(act_dep):
            aodb_records.append({
                'aodb_event_id': str(uuid.uuid4()),
                'flight_id': flight['flight_id'],
                'airport': flight['origin_airport'],
                'gate': flight['origin_gate'],
                'event_type': 'Departure',
                'timestamp': act_dep,
                'details': 'Flight departure from gate'
            })
        
    print(f"  Generated {len(aodb_records)} AODB gate events.")
    return pd.DataFrame(aodb_records)