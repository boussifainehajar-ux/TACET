"""Download the raw NHANES files (about 110 MB). Only needed to rebuild data/nhanes_adults.csv.gz."""
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw" / "nhanes"
BASE = "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/{year}/DataFiles/{name}.xpt"
TABLES = ["DEMO", "BIOPRO", "BMX", "DIQ", "BPQ", "MCQ", "KIQ_U", "SMQ", "RXQ_RX"]
CYCLES = {2013: "{}_H", 2015: "{}_I", 2017: "P_{}", 2021: "{}_L"}


def fetch(job):
    year, name = job
    path = RAW / f"{name}.XPT"
    if not path.exists():
        data = urllib.request.urlopen(BASE.format(year=year, name=name), timeout=120).read()
        if not data.startswith(b"HEADER RECORD"):
            raise RuntimeError(f"{name}: not a SAS transport file")
        path.write_bytes(data)
    return name


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    jobs = [(y, p.format(t)) for y, p in CYCLES.items() for t in TABLES + (["BPX"] if y < 2017 else ["BPXO"])]
    with ThreadPoolExecutor(6) as pool:
        print(*pool.map(fetch, jobs), sep="\n")
