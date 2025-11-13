# airops_synth/generators/flifo.py
import pandas as pd
import numpy as np
import random
import uuid
from datetime import timedelta

def run_flifo_simulation(config, schedule_df, weather_events, maint_events, RNG):
    print("Running chronological FLIFO simulation (v3 - Realistic Turnarounds)...")
    
    schedule_df = schedule_df.sort_values(by='scheduled_departure_time').reset_index()
    schedule_df['scheduled_departure_time'] = pd.to_datetime(schedule_df['scheduled_departure_time'])
    schedule_df['scheduled_arrival_time'] = pd.to_datetime(schedule_df['scheduled_arrival_time'])
    
    # Get realism parameters
    padding_factor = config.realistic_flight_time_padding_factor
    cancel_threshold = config.operational_cancellation_threshold_mins
    min_turn_time_td = timedelta(minutes=config.min_turnaround_time_mins)
    
    weather_lookup = {
        (event['airport'], event['event_date']): event 
        for event in weather_events
    }
    aog_lookup = {
        event['tail_number']: event 
        for event in maint_events if event['type'] == 'AOG'
    }
    
    aircraft_status = {} 
    crew_status = {}     
    current_sim_day = None

    flifo_records = []
    irops_log = [] 

    for _, flight in schedule_df.iterrows():
        flight_id = flight['flight_id']
        tail = flight['tail_number']
        crew = flight['crew_id']
        origin = flight['origin_airport']
        dest = flight['dest_airport']
        sched_dep = flight['scheduled_departure_time']
        sched_arr = flight['scheduled_arrival_time']
        
        # --- LOGIC 1: OVERNIGHT RESET ---
        # Prevents multi-day compounding
        if sched_dep.date() != current_sim_day:
            print(f"--- Simulating Day: {sched_dep.date()} ---")
            current_sim_day = sched_dep.date()
            aircraft_status = {} 
            crew_status = {}     
        # ---

        act_dep = sched_dep # Start with scheduled time
        flight_status = 'On-Time'
        delay_reason = None

        # Check for AOG
        if config.scenarios.get("aog", False):
            if tail in aog_lookup and aog_lookup[tail]['event_date'] == sched_dep.date():
                flight_status = 'Cancelled'
                delay_reason = 'MAINTENANCE'
                irops_log.append({
                    'flight_id': flight_id, 'event_type': 'Cancellation',
                    'cause_code': delay_reason, 'timestamp': sched_dep, 'delay_minutes': 0
                })
            
        # Check for Weather
        if flight_status != 'Cancelled' and config.scenarios.get("thunderstorm_hub", False):
            weather_at_origin = weather_lookup.get((origin, sched_dep.date()))
            if weather_at_origin:
                w_delay = int(weather_at_origin['delay_impact_mins'])
                act_dep = sched_dep + timedelta(minutes=w_delay) # Apply delay
                delay_reason = 'WEATHER'
                flight_status = 'Delayed'

        # --- LOGIC 2: DELAY RECOVERY (PADDED TURNAROUND) ---
        if flight_status != 'Cancelled':
            if tail in aircraft_status:
                inbound_aircraft = aircraft_status[tail]
                
                # The EARLIEST this plane can be ready is its last arrival + MINIMUM turn
                earliest_possible_dep = inbound_aircraft['actual_arrival_time'] + min_turn_time_td
                
                # The actual departure is the LATEST of:
                # 1. Its scheduled departure time (sched_dep)
                # 2. Any weather/previous delays (current act_dep)
                # 3. The earliest it can *physically* be ready (earliest_possible_dep)
                
                new_act_dep = max(sched_dep, act_dep, earliest_possible_dep)
                
                if new_act_dep > sched_dep and new_act_dep == earliest_possible_dep:
                    delay_reason = 'SUBSEQUENT' 
                    flight_status = 'Delayed'
                elif new_act_dep > sched_dep:
                    flight_status = 'Delayed' 
                
                # This logic inherently absorbs delays. 
                # If earliest_possible_dep is 10:55 and sched_dep is 11:00,
                # new_act_dep will be 11:00, and the flight is On-Time.
                act_dep = new_act_dep
        # --- END OF LOGIC 2 ---
            
        # Check Crew Legality
        if flight_status != 'Cancelled':
            if crew in crew_status:
                inbound_crew = crew_status[crew]
                earliest_possible_crew = inbound_crew['available_time']
                
                new_act_dep = max(act_dep, earliest_possible_crew)
                if new_act_dep > act_dep:
                    delay_reason = 'SUBSEQUENT_CREW'
                    flight_status = 'Delayed'
                act_dep = new_act_dep

                duty_start = inbound_crew['duty_start']
                flight_duration = (sched_arr - sched_dep)
                projected_duty_end = act_dep + flight_duration + timedelta(minutes=30)
                total_duty_hours = (projected_duty_end - duty_start).total_seconds() / 3600
                
                if total_duty_hours > config.max_duty_hours:
                    crew_swap_delay = int(RNG.integers(120, 240))
                    act_dep = act_dep + timedelta(minutes=crew_swap_delay)
                    delay_reason = 'CREW' 
                    flight_status = 'Delayed'
            else:
                crew_status[crew] = {
                    'duty_start': act_dep - timedelta(minutes=60),
                    'available_time': act_dep 
                }

        # Check Random Ground Delay
        if flight_status == 'On-Time' and RNG.random() < config.ground_handling_delay_probability:
            g_delay = int(RNG.integers(*config.ground_handling_delay_range_mins))
            act_dep += timedelta(minutes=g_delay)
            delay_reason = 'GROUND_HANDLING'
            flight_status = 'Delayed'
            
        # --- LOGIC 3: CANCELLATION LOGIC ---
        delay_minutes = (act_dep - sched_dep).total_seconds() / 60
        if delay_minutes > cancel_threshold:
            flight_status = 'Cancelled'
            delay_reason = 'OPERATIONS'
            irops_log.append({
                'flight_id': flight_id, 'event_type': 'Cancellation',
                'cause_code': delay_reason, 'timestamp': sched_dep, 'delay_minutes': 0
            })
            delay_minutes = 0 
        # --- END OF LOGIC 3 ---

        # Finalize and Update State
        if flight_status != 'Cancelled':
            # Flight Time Padding (another way to recover time)
            sched_duration = (sched_arr - sched_dep)
            actual_flight_duration = sched_duration * padding_factor
            
            act_arr = act_dep + actual_flight_duration 
            
            # Recalculate final delay_minutes based on *departure* time
            delay_minutes = (act_dep - sched_dep).total_seconds() / 60
            
            if delay_minutes > 0.1: # Only log if delay is > 0
                flight_status = 'Delayed'
                irops_log.append({
                    'flight_id': flight_id, 'event_type': 'Delay',
                    'cause_code': delay_reason, 'timestamp': sched_dep,
                    'delay_minutes': int(delay_minutes)
                })
            else:
                flight_status = 'On-Time' # It recovered!
                delay_minutes = 0

            aircraft_status[tail] = {'actual_arrival_time': act_arr}
            
            crew_status[crew].update({
                'location': dest, 
                'available_time': act_arr + timedelta(minutes=15)
            })
        
        flifo_records.append({
            'flight_id': flight_id,
            'tail_number': tail,
            'crew_id': crew,
            'origin_airport': origin,
            'dest_airport': dest,
            'scheduled_departure_time': sched_dep,
            'actual_departure_time': act_dep if flight_status != 'Cancelled' else pd.NaT,
            'scheduled_arrival_time': sched_arr,
            'actual_arrival_time': act_arr if flight_status != 'Cancelled' else pd.NaT,
            'flight_status': flight_status,
            'delay_reason_code': delay_reason if delay_minutes > 0 else None,
            'delay_minutes': int(delay_minutes)
        })

    flifo_df = pd.DataFrame(flifo_records)
    print(f"  Simulation complete. Logged {len(flifo_df)} FLIFO records and {len(irops_log)} IROPS events.")
    return flifo_df, irops_log