"""Wrapper kecil: baca to_scrape.txt → invoke scraper_pariwisata.py
dengan --only <nama1> <nama2> ... -n 50.

Cara jalan:
    py run_scrape_resume.py
"""
import subprocess
import sys
from pathlib import Path

LIST_FILE = Path("to_scrape.txt")
TARGET_PER_LOCATION = 50

if not LIST_FILE.exists():
    sys.exit("to_scrape.txt tidak ada. Generate dulu.")

names = [line.strip() for line in LIST_FILE.read_text(encoding="utf-8").splitlines()
         if line.strip()]
print(f"[runner] {len(names)} lokasi akan di-scrape, target {TARGET_PER_LOCATION} ulasan/lokasi")
print(f"[runner] Estimasi durasi: {len(names) * 3 / 60:.1f}–{len(names) * 5 / 60:.1f} jam")

cmd = [sys.executable, "scraper_pariwisata.py",
       "-n", str(TARGET_PER_LOCATION),
       "-o", "dataset_sulsel_final.csv",
       "--only", *names]
print(f"[runner] Total args: {len(cmd)}")
sys.stdout.flush()

# Jalankan, stream output langsung ke stdout/stderr supaya bisa di-tail
result = subprocess.run(cmd)
sys.exit(result.returncode)
