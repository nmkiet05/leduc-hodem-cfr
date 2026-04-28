"""
Leduc Hold'em Game Engine — tu chua, khong phu thuoc framework.

Luat:
  - Bo bai: 6 la (J, Q, K) x 2 chat (Spade, Heart)
  - 2 nguoi choi, moi nguoi ante 1 chip
  - Round 1: raise = 2 chips, max 2 raises
  - Lat 1 community card
  - Round 2: raise = 4 chips, max 2 raises
  - Showdown: Pair (khop community) thang, khong thi so rank K > Q > J
"""

import random


# ── Card Representation ──
# Card ID: 0=JS, 1=JH, 2=QS, 3=QH, 4=KS, 5=KH
RANK_NAMES = ['J', 'Q', 'K']
SUIT_NAMES = ['S', 'H']
NUM_CARDS = 6

# Map card_id -> asset key (dung trong GUI)
CARD_ASSET_KEYS = {
    0: 'SJ', 1: 'HJ',
    2: 'SQ', 3: 'HQ',
    4: 'SK', 5: 'HK',
}

# Rules
ANTE = 1
RAISE_AMOUNTS = [2, 4]        # Round 1: 2, Round 2: 4
MAX_RAISES_PER_ROUND = 2

# Action name <-> code mapping
ACTION_TO_CODE = {'check': 'k', 'call': 'c', 'raise': 'r', 'fold': 'f'}
CODE_TO_ACTION = {'k': 'check', 'c': 'call', 'r': 'raise', 'f': 'fold'}


def card_rank(card_id):
    """Rank index: 0=J, 1=Q, 2=K."""
    return card_id // 2


def card_rank_name(card_id):
    """Rank name: 'J', 'Q', 'K'."""
    return RANK_NAMES[card_id // 2]


def card_full_name(card_id):
    """Full name: 'JS', 'QH', etc."""
    return RANK_NAMES[card_id // 2] + SUIT_NAMES[card_id % 2]


# ── Game Engine ──

class LeducGame:
    """
    Leduc Hold'em game engine.

    Usage:
        game = LeducGame()
        state = game.reset()
        while not game.is_over():
            action = choose_action(state['legal_actions'])
            state = game.step(action)
        payoffs = game.get_payoffs()
    """

    def __init__(self):
        self._rng = random.Random()
        self.hole_cards = [0, 0]
        self.community_card = None
        self.round = 0
        self.history = []          # Full action history (action names)
        self.round_actions = []    # Actions in current round only
        self.raises_this_round = 0
        self.bets = [ANTE, ANTE]
        self.current_player = 0
        self.folded_player = None
        self._game_over = False
        self._skip_turn_switch = False

    def seed(self, s):
        self._rng.seed(s)

    # ── Reset ──

    def reset(self):
        """Deal random cards, start new hand."""
        deck = list(range(NUM_CARDS))
        self._rng.shuffle(deck)
        self.hole_cards = [deck[0], deck[1]]
        self._remaining_deck = deck[2:]
        self._init_state()
        return self.get_state(self.current_player)

    def reset_with_cards(self, p0_card, p1_card):
        """Reset with specific cards (for CFR / testing)."""
        self.hole_cards = [p0_card, p1_card]
        self._remaining_deck = [c for c in range(NUM_CARDS)
                                if c != p0_card and c != p1_card]
        self._init_state()

    def _init_state(self):
        self.community_card = None
        self.round = 0
        self.history = []
        self.round_actions = []
        self.raises_this_round = 0
        self.bets = [ANTE, ANTE]
        self.current_player = 0
        self.folded_player = None
        self._game_over = False
        self._skip_turn_switch = False

    # ── State Query ──

    def get_state(self, player_id):
        """Get state from player_id's perspective."""
        return {
            'hand': self.hole_cards[player_id],
            'hand_rank': card_rank_name(self.hole_cards[player_id]),
            'hand_asset': CARD_ASSET_KEYS[self.hole_cards[player_id]],
            'public_card': self.community_card,
            'public_rank': card_rank_name(self.community_card) if self.community_card is not None else None,
            'public_asset': CARD_ASSET_KEYS[self.community_card] if self.community_card is not None else None,
            'history': list(self.history),
            'round': self.round,
            'pot': sum(self.bets),
            'my_chips': self.bets[player_id],
            'opponent_chips': self.bets[1 - player_id],
            'legal_actions': self.get_legal_actions() if player_id == self.current_player else [],
            'current_player': self.current_player,
            'is_over': self._game_over,
        }

    def get_legal_actions(self):
        """Get legal actions for current player."""
        if self._game_over:
            return []

        has_outstanding_bet = (len(self.round_actions) > 0
                               and self.round_actions[-1] == 'raise')

        actions = []
        if has_outstanding_bet:
            actions.append('call')
            if self.raises_this_round < MAX_RAISES_PER_ROUND:
                actions.append('raise')
            actions.append('fold')
        else:
            actions.append('check')
            if self.raises_this_round < MAX_RAISES_PER_ROUND:
                actions.append('raise')
        return actions

    def is_over(self):
        return self._game_over

    # ── Step ──

    def step(self, action):
        """Execute action, return next state."""
        if self._game_over:
            raise RuntimeError("Game is already over.")

        legal = self.get_legal_actions()
        if action not in legal:
            raise ValueError(f"Action '{action}' is illegal. Legal: {legal}")

        self.history.append(action)
        self.round_actions.append(action)
        self._skip_turn_switch = False

        if action == 'fold':
            self.folded_player = self.current_player
            self._game_over = True

        elif action == 'check':
            # Both checked -> end round
            if len(self.round_actions) >= 2 and self.round_actions[-2] == 'check':
                self._end_round()

        elif action == 'call':
            # Match opponent's bet
            opponent = 1 - self.current_player
            self.bets[self.current_player] = self.bets[opponent]
            self._end_round()

        elif action == 'raise':
            # Raise: match opponent + raise_amount
            opponent = 1 - self.current_player
            raise_amt = RAISE_AMOUNTS[self.round]
            self.bets[self.current_player] = self.bets[opponent] + raise_amt
            self.raises_this_round += 1

        # Switch turn (unless _end_round already set current_player)
        if not self._game_over and not self._skip_turn_switch:
            self.current_player = 1 - self.current_player

        return self.get_state(self.current_player)

    def _end_round(self):
        """End current round."""
        if self.round == 0:
            # Deal community card
            self.community_card = self._remaining_deck[
                self._rng.randint(0, len(self._remaining_deck) - 1)
            ]
            self.round = 1
            self.round_actions = []
            self.raises_this_round = 0
            self.current_player = 0  # Player 0 always starts each round
            self._skip_turn_switch = True
        else:
            # Showdown
            self._game_over = True

    # ── Payoff ──

    def get_payoffs(self):
        """Return (payoff_p0, payoff_p1). Zero-sum."""
        if not self._game_over:
            raise RuntimeError("Game is not over yet.")

        pot = sum(self.bets)

        # Fold
        if self.folded_player is not None:
            winner = 1 - self.folded_player
            p0_payoff = (pot - self.bets[0]) if winner == 0 else -self.bets[0]
            return (p0_payoff, -p0_payoff)

        # Showdown
        winner = self._determine_winner()
        if winner is None:
            return (0, 0)

        p0_payoff = (pot - self.bets[0]) if winner == 0 else -self.bets[0]
        return (p0_payoff, -p0_payoff)

    def _determine_winner(self):
        """Determine showdown winner. Returns 0, 1, or None (draw)."""
        r0 = card_rank(self.hole_cards[0])
        r1 = card_rank(self.hole_cards[1])
        rc = card_rank(self.community_card)

        p0_pair = (r0 == rc)
        p1_pair = (r1 == rc)

        if p0_pair and not p1_pair:
            return 0
        if p1_pair and not p0_pair:
            return 1
        if p0_pair and p1_pair:
            return None  # Same rank pair -> draw

        # No pair -> compare rank
        if r0 > r1:
            return 0
        elif r1 > r0:
            return 1
        return None  # Same rank -> draw

    # ── Info Set Key (for CFR strategy lookup) ──

    def get_info_set_key(self, player_id):
        """
        Return unique info set key matching CFR trainer format.
        Format: "{rank}|{action_codes}|{public_rank}"
        Examples: "J|kk|Q", "K|kkr|J", "Q|rc|"
        """
        rank = card_rank_name(self.hole_cards[player_id])
        pub = card_rank_name(self.community_card) if self.community_card is not None else ''

        # Encode action history as short codes (no round separator — matches trainer)
        codes = ''.join(ACTION_TO_CODE[a] for a in self.history)

        return f"{rank}|{codes}|{pub}"

    # ── Utility ──

    def get_all_cards(self):
        """Return all cards (for Peek mode in GUI)."""
        return {
            'p0_hand': self.hole_cards[0],
            'p1_hand': self.hole_cards[1],
            'community': self.community_card,
        }
