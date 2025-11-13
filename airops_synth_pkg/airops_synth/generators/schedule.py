import pandas as pd
import numpy as np
import random
import uuid
from datetime import datetime, time, timedelta

def generate_schedule_and_pairings(config, RNG, crew_roster_df):
    print("Generating realistic schedule via Aircraft Rotations...")

    start_date = config.start
    num_days = config.days
    num_aircraft = config.tails

    hubs = config.hub_airports
    spokes = config.spoke_airports

    scheduled_turn_time = timedelta(minutes=config.scheduled_turnaround_time_mins)

    aircraft_list = [
        {'tail_number': f'N{RNG.integers(100, 999)}UA',
         'base_airport': RNG.choice(hubs),
         'aircraft_type': RNG.choice(['B737', 'A320']),
         'capacity': int(RNG.integers(150, 220))}
        for _ in range(num_aircraft)
    ]

    crew_list = crew_roster_df['crew_id'].tolist()
    num_crew = len(crew_list)

    flights = []
    aircraft_rotations = []
    crew_pairings = []

    current_flight_id_num = 1
    current_crew_index = 0

    tail_flight_times = {a['tail_number']: [] for a in aircraft_list}

    for aircraft in aircraft_list:
        rand_hours = int(RNG.integers(5, 9))
        current_time = start_date + timedelta(hours=rand_hours)
        current_loc = aircraft['base_airport']

        for day in range(num_days):
            day_start_time = pd.to_datetime(f"{current_time.date()}T05:00:00Z")
            current_time = max(current_time.replace(tzinfo=None), day_start_time.replace(tzinfo=None))

            flights_today = 0
            max_flights_today = config.avg_flights_per_aircraft_day

            while flights_today < max_flights_today:
                if current_loc in hubs:
                    dest = RNG.choice(spokes)
                else:
                    dest = RNG.choice(hubs)

                flight_duration_mins = int(RNG.integers(90, 300))
                flight_duration = timedelta(minutes=flight_duration_mins)

                sched_dep = current_time
                sched_arr = sched_dep + flight_duration

                prev_flights = tail_flight_times[aircraft['tail_number']]
                if prev_flights:
                    last_arrival = prev_flights[-1][1]
                    if sched_dep < last_arrival + timedelta(minutes=5):
                        current_time = last_arrival + scheduled_turn_time
                        continue

                flight_id = f"FL-{current_flight_id_num:04d}"
                current_flight_id_num += 1

                crew_id = crew_list[current_crew_index % num_crew]
                if flights_today % 2 == 1:
                    current_crew_index += 1

                flights.append({
                    'flight_id': flight_id,
                    'flight_number': f"UA{RNG.integers(100, 2999)}",
                    'tail_number': aircraft['tail_number'],
                    'aircraft_capacity': aircraft['capacity'],
                    'crew_id': crew_id,
                    'origin_airport': current_loc,
                    'dest_airport': dest,
                    'scheduled_departure_time': sched_dep,
                    'scheduled_arrival_time': sched_arr,
                    'scheduled_flight_duration_mins': flight_duration_mins
                })

                aircraft_rotations.append({
                    "tail_number": aircraft['tail_number'],
                    "flight_id": flight_id,
                    "origin_airport": current_loc,
                    "dest_airport": dest,
                    "scheduled_departure_time": sched_dep,
                    "scheduled_arrival_time": sched_arr
                })

                tail_flight_times[aircraft['tail_number']].append((sched_dep, sched_arr))

                current_loc = dest
                current_time = sched_arr + scheduled_turn_time
                flights_today += 1

    schedule_df = pd.DataFrame(flights)
    rotations_df = pd.DataFrame(aircraft_rotations)
    pairings_df = pd.DataFrame(crew_pairings)

    print(f"  Generated {len(schedule_df)} flights across {len(aircraft_list)} aircraft rotations.")
    return schedule_df, rotations_df, pairings_df
