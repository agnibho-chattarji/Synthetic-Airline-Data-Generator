# airops_synth/generators/pnr.py
import pandas as pd
import numpy as np
from faker import Faker
import uuid
import random
from datetime import timedelta
from tqdm import tqdm # Import tqdm for a progress bar

fake = Faker()

def generate_pnr_data(schedule_df, config, RNG):
    print("Generating PNR, Itinerary, Loyalty, and SSR data...")

    load_factor = config.avg_load_factor
    hubs = set(config.hub_airports)

    passengers_list = []
    itineraries_list = []
    loyalty_list = []
    ssrs_list = []

    # --- OPTIMIZATION ---
    # Pre-filter and group all possible inbound flights by their hub
    print("  Optimizing connection lookups...")
    inbound_to_hubs = schedule_df[schedule_df['dest_airport'].isin(hubs)].copy()
    inbound_to_hubs['scheduled_arrival_time'] = pd.to_datetime(inbound_to_hubs['scheduled_arrival_time'])

    # Create a dictionary of DataFrames, one for each hub
    hub_inbound_groups = {
        hub: inbound_to_hubs[inbound_to_hubs['dest_airport'] == hub] 
        for hub in hubs
    }
    # --------------------

    outbound_from_hubs = schedule_df[schedule_df['origin_airport'].isin(hubs)].copy()
    outbound_from_hubs['scheduled_departure_time'] = pd.to_datetime(outbound_from_hubs['scheduled_departure_time'])

    itinerary_id_counter = 1

    # --- ADDED PROGRESS BAR ---
    print("  Generating passengers for 36,000 flights...")
    for _, flight in tqdm(schedule_df.iterrows(), total=len(schedule_df)):
    # ------------------------
        num_passengers = int(flight['aircraft_capacity'] * load_factor * RNG.uniform(0.9, 1.1))

        for _ in range(num_passengers):
            passenger_id = str(uuid.uuid4())
            is_connecting = RNG.random() < config.connecting_passenger_ratio

            passengers_list.append({
                'passenger_id': passenger_id,
                'full_name': fake.name(),
                'contact_email': fake.email()
            })

            if RNG.random() < 0.7: 
                tier = RNG.choice(
                    config.loyalty_tier_distribution,
                    p=config.loyalty_weights
                )
                loyalty_list.append({
                    'loyalty_id': str(uuid.uuid4()),
                    'passenger_id': passenger_id,
                    'tier_level': tier
                })

            itinerary_id = f"ITIN-{itinerary_id_counter:06d}"
            itinerary_id_counter += 1
            segment_id_1 = str(uuid.uuid4())

            # --- OPTIMIZATION ---
            # Check if this flight is an outbound connection
            hub = flight['origin_airport']
            if (is_connecting and 
                hub in hubs and 
                not hub_inbound_groups[hub].empty):

                flight_departure = pd.to_datetime(flight['scheduled_departure_time'])

                min_conn_time, max_conn_time = config.connection_time_range_mins
                min_arrival = flight_departure - timedelta(minutes=max_conn_time)
                max_arrival = flight_departure - timedelta(minutes=min_conn_time)

                # Search *only* the pre-filtered DataFrame for this hub
                possible_inbounds = hub_inbound_groups[hub].query(
                    "@min_arrival <= scheduled_arrival_time <= @max_arrival"
                )
                # --------------------

                if not possible_inbounds.empty:
                    rand_state = int(RNG.integers(1, 1000000))
                    inbound_leg = possible_inbounds.sample(1, random_state=rand_state).iloc[0]
                    segment_id_2 = str(uuid.uuid4())
                    conn_time = (flight_departure - inbound_leg['scheduled_arrival_time']).total_seconds() / 60

                    itineraries_list.append({
                        'segment_id': segment_id_1, 'itinerary_id': itinerary_id,
                        'passenger_id': passenger_id, 'flight_id': inbound_leg['flight_id'],
                        'segment_order': 1, 'connection_time_minutes': None
                    })
                    itineraries_list.append({
                        'segment_id': segment_id_2, 'itinerary_id': itinerary_id,
                        'passenger_id': passenger_id, 'flight_id': flight['flight_id'],
                        'segment_order': 2, 'connection_time_minutes': int(conn_time)
                    })

                    for ssr_code, prob in config.ssr_probabilities.items():
                        if RNG.random() < prob:
                            ssrs_list.append({
                                'ssr_id': str(uuid.uuid4()), 'passenger_id': passenger_id,
                                'segment_id': segment_id_1, 'ssr_code': ssr_code
                            })
                    continue

            itineraries_list.append({
                'segment_id': segment_id_1, 'itinerary_id': itinerary_id,
                'passenger_id': passenger_id, 'flight_id': flight['flight_id'],
                'segment_order': 1, 'connection_time_minutes': None
            })

            for ssr_code, prob in config.ssr_probabilities.items():
                if RNG.random() < prob:
                    ssrs_list.append({
                        'ssr_id': str(uuid.uuid4()), 'passenger_id': passenger_id,
                        'segment_id': segment_id_1, 'ssr_code': ssr_code
                    })

    pass_df = pd.DataFrame(passengers_list)
    itin_df = pd.DataFrame(itineraries_list)
    loyal_df = pd.DataFrame(loyalty_list)
    ssr_df = pd.DataFrame(ssrs_list)

    print(f"\n  Generated {len(pass_df)} passengers, {len(itin_df)} itinerary segments.")
    return pass_df, itin_df, loyal_df, ssr_df