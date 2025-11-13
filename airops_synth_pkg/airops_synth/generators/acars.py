# airops_synth/generators/acars.py
import pandas as pd
import numpy as np
import random
import uuid
from datetime import timedelta

def generate_acars_data(config, flifo_df, RNG):
    print("Generating ACARS data (consequences of FLIFO)...")
    
    fault_prob = config.in_flight_fault_probability
    
    acars_messages = []
    
    for _, flight in flifo_df[flifo_df['flight_status'] != 'Cancelled'].iterrows():
        
        out_time = flight['actual_departure_time']
        in_time = flight['actual_arrival_time']
        
        if pd.isna(out_time) or pd.isna(in_time):
            continue
            
        # --- FIX: Cast minutes to int() ---
        off_time = out_time + timedelta(minutes=int(RNG.integers(5, 10)))
        on_time = in_time - timedelta(minutes=int(RNG.integers(3, 8)))
        
        if off_time > on_time:
            off_time = out_time + timedelta(minutes=1)
            on_time = in_time - timedelta(minutes=1)
            if off_time > on_time: 
                continue 

        messages = [
            {'message_type': 'OUT', 'timestamp': out_time, 'payload': 'Departed gate'},
            {'message_type': 'OFF', 'timestamp': off_time, 'payload': 'Takeoff'},
            {'message_type': 'ON', 'timestamp': on_time, 'payload': 'Landed'},
            {'message_type': 'IN', 'timestamp': in_time, 'payload': 'Arrived at gate'},
        ]
        
        if RNG.random() < fault_prob:
            flight_duration_mins = (on_time - off_time).total_seconds() / 60
            if flight_duration_mins > 60:
                # --- FIX: Cast minutes to int() ---
                fault_time = off_time + timedelta(minutes=int(RNG.integers(30, int(flight_duration_mins) - 30)))
                messages.append({
                    'message_type': 'FAULT',
                    'timestamp': fault_time,
                    'payload': 'Engine pressure warning 1A'
                })
            
        for msg in messages:
            acars_messages.append({
                'acars_id': str(uuid.uuid4()),
                'flight_id': flight['flight_id'],
                'tail_number': flight['tail_number'],
                'timestamp': msg['timestamp'],
                'message_type': msg['message_type'],
                'payload': msg['payload']
            })
            
    print(f"  Generated {len(acars_messages)} ACARS messages.")
    return pd.DataFrame(acars_messages)