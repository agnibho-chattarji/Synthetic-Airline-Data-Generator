import pandas as pd

def analyze_passenger_impact():
    """
    Analyzes the impact of delays on connecting passengers,
    identifying those at-risk or misconnected.
    """
    
    try:
        # Load all the required data
        flifo_df = pd.read_csv("data/flifo.csv", parse_dates=['actual_arrival_time'])
        itinerary_df = pd.read_csv("data/itinerary.csv")
        schedule_df = pd.read_csv("data/schedule.csv", parse_dates=['scheduled_departure_time'])
        loyalty_df = pd.read_csv("data/loyalty.csv")
    except FileNotFoundError:
        print("Error: Could not find data files. Run this in your local project directory.")
        return

    print("--- Analysis 3: Passenger Connection Impact ---")

    # 1. Find all delayed flights
    delayed_flights = flifo_df[flifo_df['delay_minutes'] > 0][['flight_id', 'actual_arrival_time']]

    # 2. Find passengers who were on those delayed flights
    pax_on_delayed_flights = itinerary_df.merge(delayed_flights, on='flight_id')

    # 3. Find which of these passengers have a *connection*
    connecting_pax = pax_on_delayed_flights[pax_on_delayed_flights['segment_order'] == 1]
    connecting_pax = connecting_pax.merge(
        itinerary_df[itinerary_df['segment_order'] == 2],
        on='itinerary_id',
        suffixes=('_leg1', '_leg2')
    )

    # 4. Join to get the connecting flight's departure time
    connecting_pax = connecting_pax.merge(
        schedule_df[['flight_id', 'scheduled_departure_time']],
        left_on='flight_id_leg2',
        right_on='flight_id'
    )

    # 5. The Core Logic: Calculate the *actual* connection time
    connecting_pax['connection_time_actual'] = (
        connecting_pax['scheduled_departure_time'] - connecting_pax['actual_arrival_time']
    ).dt.total_seconds() / 60

    # 6. Find all misconnected passengers (less than 30 min buffer)
    misconnected_pax = connecting_pax[connecting_pax['connection_time_actual'] < 30]

    # 7. Enrich with Loyalty data
    misconnected_pax = misconnected_pax.merge(
        loyalty_df, 
        left_on='passenger_id_leg1', 
        right_on='passenger_id', 
        how='left'
    ).fillna({'tier_level': 'Bronze'}) # Assume non-members are 'Bronze'

    print(f"\nTotal connecting passengers found on delayed flights: {len(connecting_pax)}")
    print(f"Total AT-RISK or MISCONNECTED passengers: {len(misconnected_pax)}")
    
    if not misconnected_pax.empty:
        print("\n--- High-Value Misconnected Passengers (by Tier) ---")
        print(misconnected_pax.groupby('tier_level')['passenger_id'].count())
    else:
        print("\nNo misconnected passengers found in this simulation.")

if __name__ == "__main__":
    analyze_passenger_impact()