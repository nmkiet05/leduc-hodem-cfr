"""
Leduc Hold'em GUI - Choi voi AI (CFR).

Giao dien Tkinter cho phep nguoi choi dau truc tiep voi AI da train bang CFR.
Khong phu thuoc RLCard — dung leduc_game.py va cfr_trainer.py tu viet.

Chay: python game_gui.py
"""

import tkinter as tk
from tkinter import ttk, font, messagebox
from PIL import Image, ImageTk
import os
import random

from leduc_game import LeducGame, CARD_ASSET_KEYS, card_rank_name
from cfr_trainer import CFRTrainer

# ── Assets ──
ASSET_PATH = os.path.join(os.path.dirname(__file__), 'assets')
ASSET_FILE_MAP = {
    'SJ': 'JS.png', 'SQ': 'QS.png', 'SK': 'KS.png',
    'HJ': 'JH.png', 'HQ': 'QH.png', 'HK': 'KH.png',
}
CARD_BACK_FILE = 'back.png'

# ── CFR action code <-> game action name ──
ACTION_CODE_TO_NAME = {'k': 'check', 'c': 'call', 'r': 'raise', 'f': 'fold'}
ACTION_NAME_TO_CODE = {'check': 'k', 'call': 'c', 'raise': 'r', 'fold': 'f'}


class LeducHoldemGUI:
    """Main GUI class."""

    STARTING_STACK = 20
    MODEL_PATH = 'my_cfr_model/strategy.json'

    def __init__(self, root):
        self.root = root
        self.root.title("Leduc Hold'em — You vs. AI (CFR)")
        self.root.geometry("800x620")
        self.root.configure(bg='#013220')
        self.root.resizable(False, False)

        # State
        self.peek_mode = tk.BooleanVar(value=False)
        self.last_ai_prob_text = ""
        self.player_stack = self.STARTING_STACK
        self.ai_stack = self.STARTING_STACK
        self.game = LeducGame()
        self.strategy = None

        # Fonts
        self.status_font = font.Font(family="Arial", size=14, weight="bold")
        self.prob_font = font.Font(family="Courier New", size=12, weight="bold")
        self.chip_font = font.Font(family="Arial", size=12, weight="bold")
        self.button_font = font.Font(family="Arial", size=10)

        # Load AI
        if not self._load_ai():
            return

        # Load images
        self.images = self._load_images()
        if self.images is None:
            return

        # Build UI
        self._create_widgets()
        self.start_new_game()

    # ── AI Loading ──

    def _load_ai(self):
        """Load CFR strategy tu file JSON."""
        if not os.path.exists(self.MODEL_PATH):
            messagebox.showerror(
                "Model Not Found",
                f"Khong tim thay model: {self.MODEL_PATH}\n\n"
                "Hay chay 'python train.py' truoc!")
            self.root.destroy()
            return False

        try:
            self.strategy, iters = CFRTrainer.load_strategy(self.MODEL_PATH)
            print(f"Loaded AI model ({len(self.strategy)} info sets, {iters} iterations)")
        except Exception as e:
            messagebox.showerror("Load Error", f"Loi khi load model: {e}")
            self.root.destroy()
            return False
        return True

    # ── Image Loading ──

    def _load_images(self):
        """Load card images tu assets/."""
        images = {}
        try:
            for asset_key, filename in ASSET_FILE_MAP.items():
                path = os.path.join(ASSET_PATH, filename)
                img = Image.open(path).resize((100, 150), Image.Resampling.LANCZOS)
                images[asset_key] = ImageTk.PhotoImage(img)

            back_path = os.path.join(ASSET_PATH, CARD_BACK_FILE)
            img_back = Image.open(back_path).resize((100, 150), Image.Resampling.LANCZOS)
            images['back'] = ImageTk.PhotoImage(img_back)

            images['empty'] = ImageTk.PhotoImage(
                Image.new('RGBA', (100, 150), (0, 0, 0, 0)))

        except Exception as e:
            messagebox.showerror(
                "Image Error",
                f"Loi khi load images: {e}\n\n"
                "Can thu muc 'assets/' voi 7 file PNG.")
            self.root.destroy()
            return None
        return images

    # ── UI Construction ──

    def _create_widgets(self):
        bg = self.root['bg']

        # ── AI Area ──
        ai_frame = tk.Frame(self.root, bg=bg, pady=10)
        ai_frame.pack()

        tk.Label(ai_frame, text="AI (Player 0)", fg="white", bg=bg,
                 font=self.status_font).pack()

        ai_chip_frame = tk.Frame(ai_frame, bg=bg)
        ai_chip_frame.pack()
        self.ai_stack_label = tk.Label(ai_chip_frame, text="Stack: 20",
                                       fg="white", bg=bg, font=self.chip_font, padx=10)
        self.ai_stack_label.pack(side=tk.LEFT)
        self.ai_bet_label = tk.Label(ai_chip_frame, text="Bet: 0",
                                      fg="#00FFFF", bg=bg, font=self.chip_font, padx=10)
        self.ai_bet_label.pack(side=tk.LEFT)

        self.ai_card_label = tk.Label(ai_frame, image=self.images['back'], bg=bg)
        self.ai_card_label.pack(pady=5)

        self.ai_action_label = tk.Label(ai_frame, text="", fg="#FFFF00", bg=bg,
                                         font=self.prob_font, justify=tk.LEFT, height=1)
        self.ai_action_label.pack(pady=5)

        self.ai_prob_label = tk.Label(ai_frame, text="", fg="#FFFF00", bg=bg,
                                       font=self.prob_font, justify=tk.LEFT, height=5, pady=0)
        self.ai_prob_label.pack(pady=0)

        # ── Community Area ──
        comm_frame = tk.Frame(self.root, bg=bg, pady=10)
        comm_frame.pack()

        self.pot_label = tk.Label(comm_frame, text="Pot: 0", fg="#FFA500", bg=bg,
                                   font=self.status_font)
        self.pot_label.pack(pady=(5, 5))

        s = ttk.Style()
        s.configure("TCheckbutton", background=bg, foreground="white",
                     font=self.button_font)

        self.peek_button = ttk.Checkbutton(
            comm_frame, text="Show/Hide", variable=self.peek_mode,
            command=self._on_toggle_peek, style="TCheckbutton")
        self.peek_button.pack(pady=(0, 5))

        tk.Label(comm_frame, text="Community Card", fg="white", bg=bg,
                 font=self.status_font).pack()
        self.comm_card_label = tk.Label(comm_frame, image=self.images['empty'], bg=bg)
        self.comm_card_label.pack()

        # ── Player Area ──
        player_frame = tk.Frame(self.root, bg=bg, pady=10)
        player_frame.pack()
        tk.Label(player_frame, text="YOU (Player 1)", fg="white", bg=bg,
                 font=self.status_font).pack()

        p_chip_frame = tk.Frame(player_frame, bg=bg)
        p_chip_frame.pack()
        self.player_stack_label = tk.Label(p_chip_frame, text="Stack: 20",
                                            fg="white", bg=bg, font=self.chip_font, padx=10)
        self.player_stack_label.pack(side=tk.LEFT)
        self.player_bet_label = tk.Label(p_chip_frame, text="Bet: 0",
                                          fg="#00FFFF", bg=bg, font=self.chip_font, padx=10)
        self.player_bet_label.pack(side=tk.LEFT)

        self.player_card_label = tk.Label(player_frame, image=self.images['back'], bg=bg)
        self.player_card_label.pack(pady=5)

        self.player_action_label = tk.Label(player_frame, text="", fg="#00FF00", bg=bg,
                                             font=self.prob_font, justify=tk.LEFT, height=1)
        self.player_action_label.pack(pady=5)

        # ── Action Buttons ──
        self.action_frame = tk.Frame(self.root, bg=bg, pady=10)
        self.action_frame.pack()

        self.call_btn = ttk.Button(self.action_frame, text="Call",
                                    command=lambda: self._on_human_action('call'), state='disabled')
        self.check_btn = ttk.Button(self.action_frame, text="Check",
                                     command=lambda: self._on_human_action('check'), state='disabled')
        self.raise_btn = ttk.Button(self.action_frame, text="Raise",
                                     command=lambda: self._on_human_action('raise'), state='disabled')
        self.fold_btn = ttk.Button(self.action_frame, text="Fold",
                                    command=lambda: self._on_human_action('fold'), state='disabled')

        self.call_btn.pack(side=tk.LEFT, padx=5)
        self.check_btn.pack(side=tk.LEFT, padx=5)
        self.raise_btn.pack(side=tk.LEFT, padx=5)
        self.fold_btn.pack(side=tk.LEFT, padx=5)

        self.new_game_btn = ttk.Button(self.action_frame, text="New Game",
                                        command=self.start_new_game)
        self.new_game_btn.pack(side=tk.RIGHT, padx=20)

        # ── Status Bar ──
        self.status_label = tk.Label(self.root, text="Welcome!", fg="white",
                                      bg="#333", font=self.status_font, pady=10)
        self.status_label.pack(fill=tk.X, side=tk.BOTTOM)

    # ── Game Flow ──

    def start_new_game(self):
        """Start a new hand."""
        self.last_ai_prob_text = ""
        self.player_action_label.config(text="")
        self.ai_action_label.config(text="")

        self.game.reset()

        # Show player's card (player = Player 1)
        p1_state = self.game.get_state(1)
        self.player_card_label.config(image=self.images[p1_state['hand_asset']])

        # Hide AI card & community
        self.ai_card_label.config(image=self.images['back'])
        self.comm_card_label.config(image=self.images['empty'])

        self._update_chips()
        self._set_buttons('disabled')
        self.new_game_btn.config(state='normal')
        self.peek_button.config(state='normal')
        self.status_label.config(text="New hand started!", bg="#333")

        self._on_toggle_peek()
        self._process_turn()

    def _process_turn(self):
        """Process the current turn."""
        self._update_chips()

        # Show community card if dealt
        if self.game.community_card is not None:
            asset = CARD_ASSET_KEYS[self.game.community_card]
            self.comm_card_label.config(image=self.images[asset])

        if self.game.is_over():
            self._show_game_over()
            return

        cp = self.game.current_player
        if cp == 0:
            # AI's turn
            self.status_label.config(text="AI (P0) is thinking...")
            self._set_buttons('disabled')
            self.root.after(1, self._ai_think)
        else:
            # Human's turn (Player 1)
            self.status_label.config(text="YOUR turn! (P1)")
            self.player_action_label.config(text="")
            legal = self.game.get_legal_actions()
            self.call_btn.config(state='normal' if 'call' in legal else 'disabled')
            self.check_btn.config(state='normal' if 'check' in legal else 'disabled')
            self.raise_btn.config(state='normal' if 'raise' in legal else 'disabled')
            self.fold_btn.config(state='normal' if 'fold' in legal else 'disabled')

    def _ai_think(self):
        """AI chooses action using CFR strategy."""
        # Build info set key for AI (Player 0)
        info_key = self.game.get_info_set_key(0)

        legal = self.game.get_legal_actions()
        legal_codes = [ACTION_NAME_TO_CODE[a] for a in legal]

        # Lookup strategy
        probs = {}
        if info_key in self.strategy:
            raw_probs = self.strategy[info_key]
            # Filter to legal actions only
            total = 0
            for code in legal_codes:
                p = raw_probs.get(code, 0)
                probs[code] = p
                total += p
            if total > 0:
                probs = {k: v / total for k, v in probs.items()}
            else:
                probs = {k: 1.0 / len(legal_codes) for k in legal_codes}
        else:
            # Fallback: uniform
            probs = {k: 1.0 / len(legal_codes) for k in legal_codes}

        # Sample action
        r = random.random()
        cumulative = 0
        chosen_code = legal_codes[0]
        for code in legal_codes:
            cumulative += probs.get(code, 0)
            if r <= cumulative:
                chosen_code = code
                break

        chosen_name = ACTION_CODE_TO_NAME[chosen_code]

        # Display
        self.ai_action_label.config(text=f"AI chose: {chosen_name.upper()}")

        prob_text = "Probabilities:\n"
        for code in legal_codes:
            name = ACTION_CODE_TO_NAME[code]
            p = probs.get(code, 0)
            prob_text += f"  {name.capitalize():<6}: {p:>6.1%}\n"
        self.last_ai_prob_text = prob_text.strip()

        if self.peek_mode.get():
            self.ai_prob_label.config(text=self.last_ai_prob_text)
        else:
            self.ai_prob_label.config(text="")

        # Execute after delay
        self.root.after(1000, lambda: self._execute_action(chosen_name))

    def _on_human_action(self, action_name):
        """Handle human button click."""
        self._set_buttons('disabled')
        self.player_action_label.config(text=f"YOU chose: {action_name.upper()}")
        self.root.after(1, lambda: self._execute_action(action_name))

    def _execute_action(self, action_name):
        """Execute action and continue."""
        self.game.step(action_name)
        self.root.after(1, self._process_turn)

    # ── Game Over ──

    def _show_game_over(self):
        """Display game results."""
        payoffs = self.game.get_payoffs()
        cards = self.game.get_all_cards()

        # Reveal AI card
        ai_asset = CARD_ASSET_KEYS[cards['p0_hand']]
        self.ai_card_label.config(image=self.images[ai_asset])

        # Update stacks
        p_payoff = round(payoffs[1])
        a_payoff = round(payoffs[0])
        self.player_stack += p_payoff
        self.ai_stack += a_payoff

        # Tournament end?
        if self.player_stack <= 0 or self.ai_stack <= 0:
            winner = "AI" if self.player_stack <= 0 else "YOU"
            self.status_label.config(
                text=f"TOURNAMENT OVER! {winner} wins!", bg="red")
            self.new_game_btn.config(state='disabled')
            self._set_buttons('disabled')
            return

        if self.peek_mode.get():
            self.ai_prob_label.config(text=self.last_ai_prob_text)

        if p_payoff > 0:
            self.status_label.config(text=f"YOU WIN! (+{p_payoff} chips)")
        elif p_payoff < 0:
            self.status_label.config(text=f"YOU LOSE! ({p_payoff} chips)")
        else:
            self.status_label.config(text="DRAW!")

        self._update_chips()
        self.new_game_btn.config(state='normal')
        self._set_buttons('disabled')

    # ── UI Helpers ──

    def _update_chips(self):
        """Update chip display."""
        state0 = self.game.get_state(0)
        state1 = self.game.get_state(1)

        ai_bet = state0['my_chips']
        p_bet = state1['my_chips']

        self.ai_stack_label.config(text=f"Stack: {self.ai_stack - ai_bet}")
        self.ai_bet_label.config(text=f"Bet: {ai_bet}")
        self.player_stack_label.config(text=f"Stack: {self.player_stack - p_bet}")
        self.player_bet_label.config(text=f"Bet: {p_bet}")
        self.pot_label.config(text=f"Pot: {ai_bet + p_bet}")

    def _set_buttons(self, state):
        self.call_btn.config(state=state)
        self.check_btn.config(state=state)
        self.raise_btn.config(state=state)
        self.fold_btn.config(state=state)

    def _on_toggle_peek(self):
        """Toggle peek mode - show/hide AI info."""
        if self.game.is_over():
            cards = self.game.get_all_cards()
            ai_asset = CARD_ASSET_KEYS[cards['p0_hand']]
            self.ai_card_label.config(image=self.images[ai_asset])
            if self.peek_mode.get():
                self.ai_prob_label.config(text=self.last_ai_prob_text)
            else:
                self.ai_prob_label.config(text="")
            return

        if self.peek_mode.get():
            cards = self.game.get_all_cards()
            ai_asset = CARD_ASSET_KEYS[cards['p0_hand']]
            self.ai_card_label.config(image=self.images[ai_asset])
            self.ai_prob_label.config(text=self.last_ai_prob_text)
        else:
            self.ai_card_label.config(image=self.images['back'])
            self.ai_prob_label.config(text="")


# ── Main ──
if __name__ == "__main__":
    root = tk.Tk()
    app = LeducHoldemGUI(root)
    root.mainloop()