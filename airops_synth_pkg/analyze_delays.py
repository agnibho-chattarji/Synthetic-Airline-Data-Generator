import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

def analyze_operational_impact():
    """
    Analyzes root causes of delays and visualizes a
    'trickle-down' chain for a single aircraft.
    """
    
    # Load the key data files
    try:
        flifo_df = pd.read_csv("data/flifo.csv", parse_dates=['scheduled_departure_time', 'actual_departure_time', 'scheduled_arrival_time', 'actual_arrival_time'])
        irops_df = pd.read_csv("data/irops.csv")
        schedule_df = pd.read_csv("data/schedule.csv")
    except FileNotFoundError:
        print("Error: Could not find 'data/flifo.csv' or 'data/irops.csv'.")
        print("Please ensure the simulation was run and the files are in the 'data' directory.")
        return

    print("--- Analysis 1: Root Cause of Delays ---")

    if irops_df.empty or 'cause_code' not in irops_df.columns:
        print("No IROPS events were generated, or 'cause_code' column is missing.")
    else:
        # Group by the cause code and sum the delay minutes
        delay_by_cause = irops_df.groupby('cause_code')['delay_minutes'].sum().sort_values()
        
        if delay_by_cause.empty:
            print("No delays recorded in irops.csv.")
        else:
            print(delay_by_cause)
            
            # Plot: Bar chart of delay by cause
            plt.figure(figsize=(10, 6))
            delay_by_cause.plot(kind='barh', color='darkred')
            plt.title('Total Delay Minutes by Root Cause')
            plt.xlabel('Total Delay Minutes')
            plt.ylabel('Delay Cause Code')
            plt.tight_layout()
            plt.savefig("delay_by_cause_barchart.png")
            print("\nSaved 'delay_by_cause_barchart.png' to disk.")
            

    print("\n--- Analysis 2: Visualizing a 'Trickle-Down' Effect ---")

    # Find a flight that had a non-subsequent delay
    root_cause_flight = irops_df[
        (irops_df['cause_code'] != 'SUBSEQUENT') & 
        (irops_df['cause_code'] != 'SUBSEQUENT_CREW') &
        (irops_df['delay_minutes'] > 0)
    ].head(1)

    if root_cause_flight.empty:
        print("No root-cause delays found to analyze.")
    else:
        root_flight_id = root_cause_flight['flight_id'].iloc[0]
        
        # Find the tail number for this flight
        try:
            tail_number_to_track = flifo_df[flifo_df['flight_id'] == root_flight_id]['tail_number'].iloc[0]
            print(f"Tracking tail_number: {tail_number_to_track} (from root cause flight {root_flight_id})")

            # Get all flights for this single tail number
            rotation_df = flifo_df[flifo_df['tail_number'] == tail_number_to_track].sort_values(by='scheduled_departure_time')
            
            if len(rotation_df) < 2:
                print("This tail number only had one flight, cannot show trickle-down.")
            else:
                print(f"Found {len(rotation_df)} flights for this tail.")

                # Create the Gantt Chart
                fig, ax = plt.subplots(figsize=(15, 8))
                
                y_labels = []
                
                for idx, flight in enumerate(rotation_df.itertuples()):
                    flight_label = f"{flight.flight_id}\n({flight.origin_airport} -> {flight.dest_airport})"
                    y_labels.append(flight_label)

                    # 1. Plot the SCHEDULED bar (in blue)
                    ax.barh(
                        flight_label, 
                        left=flight.scheduled_departure_time, 
                        width=(flight.scheduled_arrival_time - flight.scheduled_departure_time),
                        color='blue', 
                        alpha=0.3,
                        label='Scheduled' if idx == 0 else ""
                    )
                    
                    # 2. Plot the ACTUAL bar (in red)
                    if pd.notna(flight.actual_departure_time) and pd.notna(flight.actual_arrival_time):
                        ax.barh(
                            flight_label,
                            left=flight.actual_departure_time,
                            width=(flight.actual_arrival_time - flight.actual_departure_time),
                            color='red',
                            alpha=0.7,
                            label='Actual' if idx == 0 else ""
                        )

                # Format the chart
                ax.set_xlabel('Time')
                ax.set_ylabel('Flight')
                ax.set_title(f'Aircraft Rotation Gantt Chart for Tail: {tail_number_to_track}')
                ax.legend()
                ax.grid(axis='x', linestyle=':', color='gray')
                
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
                
                plt.tight_layout()
                plt.savefig("trickle_down_gantt_chart.png")
                print("Saved 'trickle_down_gantt_chart.png' to disk.")
                
        
        except IndexError:
            print(f"Error: Could not find tail_number for flight {root_flight_id} in flifo.csv.")

if __name__ == "__main__":
    analyze_operational_impact()