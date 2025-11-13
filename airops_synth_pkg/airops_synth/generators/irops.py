# airops_synth/generators/irops.py
import pandas as pd

def generate_historical_irops(config, irops_log):
    print("Saving IROPS log...")
    
    if not irops_log:
        print("  No IROPS events were generated in the simulation.")
        return pd.DataFrame()
        
    irops_df = pd.DataFrame(irops_log)
    
    cols = ['flight_id', 'event_type', 'cause_code', 'timestamp', 'delay_minutes']
    for col in cols:
        if col not in irops_df.columns:
            irops_df[col] = None
            
    print(f"  Saved {len(irops_df)} total IROPS events.")
    return irops_df[cols]