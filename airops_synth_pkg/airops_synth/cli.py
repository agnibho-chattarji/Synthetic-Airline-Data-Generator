import argparse, sys
from .config import load_config
from .pipeline import build_all
from .io import save_tables
from .validators import check_referential, check_temporal

def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate synthetic integrated IROPS datasets")
    parser.add_argument("--config", "-c", help="Path to YAML config", default=None)
    parser.add_argument("--out", "-o", help="Output directory", default=None)
    parser.add_argument("--format", "-f", help="csv|parquet", default=None)
    args = parser.parse_args(argv)

    cfg = load_config(args.config)
    if args.out: cfg.out_root = args.out
    if args.format: cfg.out_format = args.format.lower()

    dfs = build_all(cfg)
    paths = save_tables(dfs, cfg.out_root, cfg.out_format)

    ok1, m1 = check_referential(dfs)
    ok2, m2 = check_temporal(dfs)
    print("Saved tables:")
    for k, v in paths.items():
        print(f" - {k}: {v}")
    if not (ok1 and ok2):
        print("Validation warnings:")
        for m in m1 + m2:
            print(" *", m)
    else:
        print("All basic validations passed.")
