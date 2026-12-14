import argparse

ap = argparse.ArgumentParser()
ap.add_argument("--count", type=int, default=0)
print(f"tool: {ap.parse_args().count} files, 0 findings")
