import json
import os

def load_nis2_seed(seed_path=None):
    if seed_path is None:
        seed_path = os.path.join(os.path.dirname(__file__), '../data/nis2_controls_seed.json')
    with open(seed_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    return data
