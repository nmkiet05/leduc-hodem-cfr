# Leduc Hold'em AI — CFR (Counterfactual Regret Minimization)

A poker AI for **Leduc Hold'em** using **Counterfactual Regret Minimization (CFR)** — converging to **Nash Equilibrium**.

Fully self-contained implementation from scratch. **No framework dependency** — no RLCard, no patching required.

> **Course:** Artificial Intelligence — Can Tho University

---

## Quick Start

```bash
# 1. Clone
git clone https://github.com/nmkiet05/leduc-hodem-cfr.git
cd leduc-hodem-cfr

# 2. Create and activate virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

# 3. Install dependencies (only numpy + pillow)
pip install -r requirements.txt

# 4. Train the AI (~2 minutes)
python train.py

# 5. Play against the AI
python game_gui.py
```

**No framework patching required.** Clone, install, run.

---

## Project Structure

```
leduc-holdem-cfr/
├── leduc_game.py      # Game engine — correct Leduc Hold'em rules
├── cfr_trainer.py     # CFR algorithm — implemented from scratch
├── train.py           # Training script
├── game_gui.py        # GUI (Tkinter) — play vs AI
├── requirements.txt   # Dependencies: numpy, pillow
├── my_cfr_model/
│   └── strategy.json  # Pre-trained model (Nash Equilibrium strategy)
├── assets/            # Card images
│   ├── JS.png, JH.png
│   ├── QS.png, QH.png
│   ├── KS.png, KH.png
│   └── back.png
└── README.md
```

### Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────┐
│  leduc_game.py   │────>│  cfr_trainer.py   │────>│  train.py    │
│  (Game Engine)   │     │  (CFR Algorithm)  │     │  (Training)  │
└────────┬────────┘     └──────────────────┘     └──────────────┘
         │
         v
┌─────────────────┐
│  game_gui.py     │  <-- Loads strategy.json
│  (GUI - Tkinter) │
└─────────────────┘
```

---

## Leduc Hold'em — Rules

Leduc Hold'em is a **simplified poker variant** commonly used in AI research:

| Parameter | Value |
|---|---|
| Deck | 6 cards: J, Q, K × 2 suits (Spade, Heart) |
| Players | 2 |
| Ante | 1 chip each |
| Round 1 | Raise = 2 chips, max 2 raises |
| Round 2 | Raise = 4 chips, max 2 raises |
| Community card | 1 card, dealt after Round 1 |
| Actions | check, call, raise, fold |
| Showdown | Pair (matches community) wins; otherwise highest rank: K > Q > J |

### Game Flow

```
1. Each player posts 1 chip (ante)
2. Deal 1 private card to each player
3. Round 1: check/raise/call/fold (raise = 2 chips)
4. Deal 1 community card
5. Round 2: check/raise/call/fold (raise = 4 chips)
6. Showdown: Pair > High card, K > Q > J
```

---

## CFR Algorithm

**Counterfactual Regret Minimization** is an algorithm for finding **Nash Equilibrium strategies** in imperfect-information games.

### How It Works

1. **Information Sets**: Each game state is grouped by what the player **knows** (their card + community card + action history). The opponent's card is **unknown**.

2. **Regret Matching**: At each information set, the AI tracks "regret" — how much it "wishes" it had chosen a different action. Actions with higher regret are chosen more often.

3. **Convergence**: After enough iterations, the **average strategy** converges to Nash Equilibrium — an optimal strategy that cannot be exploited.

### Implementation

```
For each iteration:
  For each possible deal (30 combinations):
    Traverse the entire game tree (recursive)
    At each decision node:
      - Compute strategy via Regret Matching
      - Recurse for each action
      - Update cumulative regrets
```

### Results

After 10,000 iterations, the AI discovers **288 information sets** with near-Nash Equilibrium strategies:

| Situation | Strategy |
|---|---|
| J at start | Check 92%, Raise 8% |
| K at start | Check 24%, Raise 76% |
| J pair (community = J) | Check (slowplay) → raise when opponent raises |
| K pair (community = K) | Raise 99% |

---

## GUI Features

- **Play directly** against the trained AI
- **4 action buttons**: Call, Check, Raise, Fold (only valid actions shown)
- **Show/Hide mode**: Toggle to see AI's cards + decision probabilities
- **Tournament mode**: Each player starts with 20 chips, play multiple hands
- **Stack tracking**: Displays remaining chips + current bets

---

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.10+ |
| Algorithm | Vanilla CFR (implemented from scratch) |
| GUI | Tkinter + Pillow |
| Model format | JSON (human-readable, debuggable) |
| Dependencies | numpy, pillow |

---

## Why Implement From Scratch?

1. **No framework patching**: RLCard implements incorrect Leduc rules (uses Texas Hold'em SB/BB instead of Ante). Instead of patching, we implemented it correctly.
2. **Deep understanding**: Implementing CFR from scratch provides insight into every step: regret matching, tree traversal, convergence.
3. **Debuggable**: The model is saved as JSON — you can open it and inspect every information set and its probabilities.
4. **Self-contained**: Anyone can clone and run without complex configuration.

---

## References

- Zinkevich et al., "Regret Minimization in Games with Incomplete Information", NIPS 2007
- Southey et al., "Bayes' Bluff: Opponent Modelling in Poker", UAI 2005
- [RLCard Documentation](https://rlcard.org/) — referenced, but not used