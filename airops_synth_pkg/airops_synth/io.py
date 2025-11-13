import os
from typing import Dict
import pandas as pd
from .utils import ensure_dir

def save_tables(tables: Dict[str, pd.DataFrame], root: str, fmt: str="csv"):
    ensure_dir(root)
    paths={}
    for name, df in tables.items():
        path = os.path.join(root, f"{name}.{fmt}")
        if fmt=="csv":
            df.to_csv(path, index=False)
        elif fmt=="parquet":
            df.to_parquet(path, index=False)
        else:
            raise ValueError("Unsupported format")
        paths[name]=path
    return paths
