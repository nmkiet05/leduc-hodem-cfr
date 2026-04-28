"""
CFR (Counterfactual Regret Minimization) Trainer cho Leduc Hold'em.

Tu implement Vanilla CFR — khong phu thuoc RLCard hay bat ky framework nao.
Duyet toan bo game tree moi iteration, hoi tu ve Nash Equilibrium.

Output: file JSON chua average strategy cho moi information set.
"""

import json
import os

# ── Card constants (inline de tranh overhead import) ──
NUM_CARDS = 6
ANTE = 1
RAISE_AMOUNTS = (2, 4)
MAX_RAISES = 2
_RANK_NAMES = ('J', 'Q', 'K')


def _card_rank(card_id):
    return card_id >> 1  # card_id // 2


def _card_rank_name(card_id):
    return _RANK_NAMES[card_id >> 1]


class InfoSetNode:
    """Mot node trong cay CFR — dai dien 1 information set."""
    __slots__ = ('actions', 'regret', 'cum_strategy')

    def __init__(self, actions):
        n = len(actions)
        self.actions = actions
        self.regret = [0.0] * n
        self.cum_strategy = [0.0] * n

    def get_strategy(self, weight):
        """Regret Matching + tich luy strategy."""
        n = len(self.actions)
        strategy = [0.0] * n
        total = 0.0
        for i in range(n):
            v = self.regret[i]
            if v > 0:
                strategy[i] = v
                total += v

        if total > 0:
            inv = 1.0 / total
            for i in range(n):
                strategy[i] *= inv
        else:
            inv = 1.0 / n
            for i in range(n):
                strategy[i] = inv

        for i in range(n):
            self.cum_strategy[i] += weight * strategy[i]

        return strategy

    def get_average_strategy(self):
        """Average strategy — output cuoi cung."""
        total = sum(self.cum_strategy)
        n = len(self.actions)
        if total > 0:
            inv = 1.0 / total
            return {self.actions[i]: self.cum_strategy[i] * inv for i in range(n)}
        else:
            inv = 1.0 / n
            return {self.actions[i]: inv for i in range(n)}


class CFRTrainer:
    """Vanilla CFR trainer cho Leduc Hold'em."""

    def __init__(self):
        self.nodes = {}  # key -> InfoSetNode
        self.iterations = 0

    def train(self, num_iterations, log_interval=1000):
        """Chay CFR num_iterations lan."""
        print(f"  Training CFR: {num_iterations:,} iterations")
        print(f"  Tree: {NUM_CARDS * (NUM_CARDS - 1)} deals/iter\n")

        for i in range(1, num_iterations + 1):
            for p0 in range(NUM_CARDS):
                for p1 in range(NUM_CARDS):
                    if p0 != p1:
                        self._cfr(p0, p1, None, '', 0, ANTE, ANTE, 1.0, 1.0)
            self.iterations = i
            if i % log_interval == 0:
                print(f"    {i:>7,} / {num_iterations:,}")

        print(f"\n  Done! {len(self.nodes)} information sets found.")

    def _cfr(self, p0c, p1c, cc, hist, rnd, b0, b1, rp0, rp1):
        """
        Core CFR recursion. Returns utility for Player 0.

        Args:
            p0c, p1c: hole card IDs for player 0, 1
            cc: community card ID or None
            hist: action history string (e.g. 'kk', 'krc', 'kkrc')
            rnd: round number (0 or 1)
            b0, b1: chips bet by player 0, 1
            rp0, rp1: reach probabilities
        """
        # ── Extract round actions ──
        ra = self._round_actions(hist, rnd)

        # ── Terminal: fold ──
        if ra and ra[-1] == 'f':
            folder = (len(ra) - 1) % 2
            pot = b0 + b1
            if folder == 0:
                return -b0       # P0 folded, loses their bet
            else:
                return pot - b0  # P1 folded, P0 wins pot

        # ── Round over? ──
        if self._round_done(ra):
            if rnd == 0:
                # Chance: enumerate community cards
                val = 0.0
                remaining = []
                for c in range(NUM_CARDS):
                    if c != p0c and c != p1c:
                        remaining.append(c)
                prob = 1.0 / len(remaining)
                for comm in remaining:
                    val += prob * self._cfr(p0c, p1c, comm, hist, 1, b0, b1, rp0, rp1)
                return val
            else:
                # Showdown
                return self._showdown(p0c, p1c, cc, b0, b1)

        # ── Decision node ──
        cp = len(ra) % 2  # current player (0 or 1)
        card = p0c if cp == 0 else p1c

        # Info set key
        rk = _RANK_NAMES[card >> 1]
        pk = _RANK_NAMES[cc >> 1] if cc is not None else ''
        key = f"{rk}|{hist}|{pk}"

        # Legal actions
        legal = self._legal(ra)

        # Get/create node
        node = self.nodes.get(key)
        if node is None:
            node = InfoSetNode(legal)
            self.nodes[key] = node

        # Strategy
        rp_cur = rp0 if cp == 0 else rp1
        strategy = node.get_strategy(rp_cur)

        # Recurse
        n = len(legal)
        utils = [0.0] * n
        node_util = 0.0

        rp_opp = rp1 if cp == 0 else rp0

        for i in range(n):
            a = legal[i]
            nb0, nb1 = b0, b1

            if a == 'c':  # call
                if cp == 0:
                    nb0 = nb1
                else:
                    nb1 = nb0
            elif a == 'r':  # raise
                ra_amt = RAISE_AMOUNTS[rnd]
                if cp == 0:
                    nb0 = nb1 + ra_amt
                else:
                    nb1 = nb0 + ra_amt

            new_rp0 = rp0 * strategy[i] if cp == 0 else rp0
            new_rp1 = rp1 * strategy[i] if cp == 1 else rp1

            utils[i] = self._cfr(p0c, p1c, cc, hist + a, rnd,
                                  nb0, nb1, new_rp0, new_rp1)
            node_util += strategy[i] * utils[i]

        # Update regrets
        mult = 1.0 if cp == 0 else -1.0
        for i in range(n):
            regret = mult * (utils[i] - node_util)
            node.regret[i] += rp_opp * regret

        return node_util

    # ── Helpers ──

    def _round_actions(self, hist, rnd):
        """Get actions for the current round."""
        if rnd == 0:
            return hist
        # Find where round 0 ends
        for i in range(2, len(hist) + 1):
            sub = hist[:i]
            if self._round_done(sub):
                return hist[i:]
        return ''

    @staticmethod
    def _round_done(ra):
        """Check if round actions sequence is complete."""
        n = len(ra)
        if n == 0:
            return False
        last = ra[-1]
        if last == 'f':
            return True
        if n >= 2 and ra[-2] == 'k' and last == 'k':
            return True
        if last == 'c' and 'r' in ra:
            return True
        return False

    @staticmethod
    def _legal(ra):
        """Get legal actions from round actions."""
        has_bet = len(ra) > 0 and ra[-1] == 'r'
        n_raises = ra.count('r')

        if has_bet:
            if n_raises < MAX_RAISES:
                return ('c', 'r', 'f')
            return ('c', 'f')
        else:
            if n_raises < MAX_RAISES:
                return ('k', 'r')
            return ('k',)

    @staticmethod
    def _showdown(p0c, p1c, cc, b0, b1):
        """Compute P0 payoff at showdown."""
        r0 = p0c >> 1
        r1 = p1c >> 1
        rc = cc >> 1
        pot = b0 + b1

        p0_pair = (r0 == rc)
        p1_pair = (r1 == rc)

        if p0_pair and not p1_pair:
            return pot - b0
        if p1_pair and not p0_pair:
            return -b0
        if r0 > r1:
            return pot - b0
        if r1 > r0:
            return -b0
        return 0

    # ── Save / Load ──

    def save(self, path):
        """Save average strategy as JSON."""
        dirname = os.path.dirname(path)
        if dirname:
            os.makedirs(dirname, exist_ok=True)

        strategy_data = {}
        for key, node in self.nodes.items():
            strategy_data[key] = {
                'actions': list(node.actions),
                'strategy': node.get_average_strategy(),
            }

        data = {
            'iterations': self.iterations,
            'num_info_sets': len(self.nodes),
            'strategy': strategy_data,
        }

        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"  Saved {len(strategy_data)} info sets -> {path}")

    @staticmethod
    def load_strategy(path):
        """Load average strategy from JSON. Returns (dict, iterations)."""
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        strategy = {}
        for key, nd in data['strategy'].items():
            strategy[key] = nd['strategy']

        return strategy, data.get('iterations', 0)
