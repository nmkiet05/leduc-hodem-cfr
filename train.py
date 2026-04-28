"""
Script huan luyen AI Leduc Hold'em bang thuat toan CFR.

Chay: python train.py
Output: my_cfr_model/strategy.json
"""

import time
import sys

# Fix encoding cho Windows console
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass

from cfr_trainer import CFRTrainer

# -- Config --
NUM_ITERATIONS = 10000
MODEL_PATH = 'my_cfr_model/strategy.json'
LOG_INTERVAL = 1000

# -- Train --
print("=" * 55)
print("  LEDUC HOLD'EM - CFR TRAINING")
print("  Vanilla CFR (Counterfactual Regret Minimization)")
print("=" * 55)
print()

trainer = CFRTrainer()

start_time = time.time()
trainer.train(num_iterations=NUM_ITERATIONS, log_interval=LOG_INTERVAL)
elapsed = time.time() - start_time

print(f"\n  Time: {elapsed:.1f}s ({NUM_ITERATIONS / elapsed:.0f} iter/s)")

# -- Save --
trainer.save(MODEL_PATH)

# -- Sample strategies --
print("\n" + "=" * 55)
print("  SAMPLE STRATEGIES (Nash Equilibrium)")
print("=" * 55)

strategy, _ = CFRTrainer.load_strategy(MODEL_PATH)

samples = [
    ('J||',       'J at start (no community)'),
    ('Q||',       'Q at start'),
    ('K||',       'K at start'),
    ('J|kk|J',    'J after check-check, community=J (PAIR!)'),
    ('K|kk|K',    'K after check-check, community=K (PAIR!)'),
    ('J|kk|K',    'J after check-check, community=K (no pair)'),
]

for key, desc in samples:
    if key in strategy:
        probs = strategy[key]
        prob_str = ', '.join(f"{a}:{p:.0%}" for a, p in probs.items())
        print(f"  {desc}")
        print(f"    [{key}] -> {prob_str}")

print()
print("  Done! Run 'python game_gui.py' to play vs AI.")