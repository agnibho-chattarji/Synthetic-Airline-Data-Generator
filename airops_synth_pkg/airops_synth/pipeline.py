# airops_synth/pipeline.py

import pandas as pd
from .utils import rng
from .config import load_config
from collections import defaultdict
from datetime import datetime

# Import all new generators
from .generators import (
    schedule, pnr, maintenance, weather, 
    flifo, aodb, crew, acars, irops
)

def build_all(cfg):
    """
    Runs the full synthetic data pipeline in a causally-linked order,
    returning a dictionary of dataframes as expected by cli.py.
    """
    print("Starting synthetic data pipeline...")
    RNG = rng(cfg.seed) # Use the RNG from utils
    
    # --- STAGE 1: The "Plan" ---
    
    # Generate Crew Roster FIRST (Single Source of Truth)
    print("Stage 1: Generating 'Crew Roster' (Single Source of Truth)...")
    crew_roster = crew.gen_crew(RNG, cfg.crew_per_role, cfg.airports)
    
    # Pass the roster *into* the schedule generator
    print("Stage 1: Generating the 'Plan' (Schedule, Rotations, Crew)...")
    schedule_df, rotations_df, crew_pairings_df = schedule.generate_schedule_and_pairings(
        cfg, RNG, crew_roster
    )
    tail_times = defaultdict(list)
    for _, row in schedule_df.iterrows():
        dep = pd.to_datetime(row['scheduled_departure_time'])
        arr = pd.to_datetime(row['scheduled_arrival_time'])
        tail_times[row['tail_number']].append((dep, arr))

    violations = []
    for tail, times in tail_times.items():
        times.sort()
        for i in range(1, len(times)):
            if times[i][0] < times[i-1][1]:  # overlap
                violations.append((tail, times[i-1], times[i]))

    print(f"🛑 Detected {len(violations)} overlapping flights for same tail_number")
    
    print("Stage 1: Generating Passengers and Itineraries...")
    pass_df, itin_df, loyal_df, ssr_df = pnr.generate_pnr_data(schedule_df, cfg, RNG)

    # --- STAGE 2: The "Root Cause Disruptions" ---
    print("Stage 2: Generating 'Root Cause' Disruptions (Weather, Maintenance)...")
    weather_events = weather.generate_weather_events(cfg, RNG)
    weather_df = pd.DataFrame(weather_events)
    
    maint_events = maintenance.generate_maintenance_events(cfg, rotations_df, RNG)
    maint_df = pd.DataFrame(maint_events)

    # --- STAGE 3: The "Simulation" ---
    # This is the call that was failing. It now calls the new flifo function.
    print("Stage 3: Running Chronological Simulation (FLIFO)...")
    flifo_df, irops_log = flifo.run_flifo_simulation(
        cfg, 
        schedule_df, 
        weather_events, 
        maint_events,
        RNG
    )

    # --- STAGE 4: The "Consequence Logs" ---
    print("Stage 4: Generating 'Consequence' Logs (AODB, Crew Duty)...")
    
    irops_df = irops.generate_historical_irops(cfg, irops_log)
    aodb_df = aodb.generate_aodb_data(cfg, flifo_df, RNG)
    
    # Generate new "actual" duty logs based on simulation
    crew_duty_df = crew.generate_crew_duty_logs(cfg, flifo_df, crew_roster)
    
    acars_df = acars.generate_acars_data(cfg, flifo_df, RNG)
    
    print("Pipeline build complete. Returning dataframes to CLI for saving.")
    return {
        "schedule": schedule_df,
        "aircraft_rotations": rotations_df,
        "crew_pairings": crew_pairings_df,
        "passenger": pass_df,
        "itinerary": itin_df,
        "loyalty": loyal_df,
        "ssr": ssr_df,
        "weather": weather_df,
        "maintenance": maint_df,
        "flifo": flifo_df,
        "irops": irops_df,
        "aodb": aodb_df,
        "crew_roster": crew_roster,
        "crew_duty_logs": crew_duty_df,
        "acars": acars_df
    }