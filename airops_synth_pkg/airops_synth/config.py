# airops_synth/config.py
import yaml
import pandas as pd
from box import Box

def load_config(path: str = None) -> Box:
    """
    Loads the config.yaml file and returns a Box object.
    This object allows dot-notation access (e.g., config.start)
    for all keys in the YAML, including nested ones.
    """
    if path is None:
        path = "config/config.yaml"
    
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    
    # Convert to Box object for easy dot-notation access
    config_box = Box(cfg)
    
    # Convert start time
    config_box.start = pd.Timestamp(config_box.start)
    
    # Flatten the 'output' keys for cli.py
    if 'output' in config_box:
        config_box.out_root = config_box.output.root
        config_box.out_format = config_box.output.format

    # Add derived properties for compatibility
    config_box.hub_airports = [config_box.hub]
    config_box.spoke_airports = [a for a in config_box.airports if a != config_box.hub]
    config_box.num_aircraft = config_box.tails
    config_box.num_crew_members = sum(config_box.crew_per_role.values())
    
    return config_box