import json
import os
import random
import sys
import tkinter as tk
from tkinter import messagebox
from tkinter import ttk

"""
SUPER-UNAPRIJEĐENA VERZIJA
— Moderni UI (svijetla/tamna tema, paneli, tipke, kartice s efektom hover/odabira)
— Brzi ulog čipkama + slider + polje
— Tipkovničke kratice: N (nova ruka), H (hit), S (stand), D (draw), F (showdown), ESC (natrag), T (tema)
— Statičke i live statistike + dijalog "Statistika" + reset napretka
— Jednostavne animacije dijeljenja karata (sekvencijalno dodavanje) i otkrivanja
— Zvukovi (ako su podržani) uz mogućnost isključenja
— Spremanje napretka i postavki u progress.json

Igre: Blackjack + 5-Card Draw Poker
"""

# ==========================
# Konstante i pomoćne strukture
# ==========================
SUITS = ['♠', '♥', '♦', '♣']
RANKS = ['2','3','4','5','6','7','8','9','10','J','Q','K','A']
RANK_VALUES = {r:i for i,r in enumerate(RANKS, start=2)}

SAVE_FILE = 'progress.json'

DEFAULT_PROGRESS = {
    'bankroll': 1000,
    'blackjack': {'wins':0, 'losses':0, 'pushes':0, 'hands':0},
    'poker': {'wins':0, 'losses':0, 'ties':0, 'hands':0},
    'settings': {'theme':'dark', 'sounds': True, 'default_bet': 50}
}

# ==========================
# Spremanje / učitavanje napretka
# ==========================

def load_progress():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # osiguraj sve ključeve
            def merge(default, dst):
                for k,v in default.items():
                    if k not in dst:
                        dst[k] = v
                    elif isinstance(v, dict):
                        merge(v, dst[k])
            merge(DEFAULT_PROGRESS, data)
            return data
        except Exception:
            return DEFAULT_PROGRESS.copy()
    return DEFAULT_PROGRESS.copy()

def save_progress(progress):
    try:
        with open(SAVE_FILE, 'w', encoding='utf-8') as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print('Greška spremanja:', e)

# ==========================
# Špil karata
# ==========================
class Deck:
    def __init__(self):
        self.cards = [(r, s) for s in SUITS for r in RANKS]
        random.shuffle(self.cards)

    def draw(self, n=1):
        drawn = []
        for _ in range(n):
            if not self.cards:
                self.__init__()
            drawn.append(self.cards.pop())
        return drawn if n>1 else drawn[0]

# ==========================
# Evaluacija Poker ruke (5-card draw)
# ==========================
POKER_RANK_NAMES = {
    8: 'Royal Flush',
    7: 'Straight Flush',
    6: 'Kare (Four of a Kind)',
    5: 'Full House',
    4: 'Flush',
    3: 'Straight',
    2: 'Tris (Three of a Kind)',
    1: 'Dva para (Two Pair)',
    0: 'Par (One Pair)',
    -1:'Visoka karta (High Card)'
}

def hand_rank_5(cards):
    ranks = sorted([RANK_VALUES[r] for r,_ in cards], reverse=True)
    suits = [s for _,s in cards]

    is_straight = False
    straight_high = None
    rset = set(ranks)
    if len(rset) == 5:
        r_sorted = sorted(rset)
        if max(r_sorted) - min(r_sorted) == 4:
            is_straight = True
            straight_high = max(r_sorted)
        if rset == {14,2,3,4,5}:
            is_straight = True
            straight_high = 5

    is_flush = len(set(suits)) == 1

    counts = {}
    for rv in ranks:
        counts[rv] = counts.get(rv,0)+1
    by_count = sorted(counts.items(), key=lambda x:(x[1], x[0]), reverse=True)
    counts_sorted = [c for r,c in by_count]
    ranks_by_group = [r for r,c in by_count]

    if is_straight and is_flush:
        if straight_high == 14:
            return (8, [14])
        return (7, [straight_high])
    if counts_sorted[0] == 4:
        four = ranks_by_group[0]
        kicker = max([r for r in ranks if r != four])
        return (6, [four, kicker])
    if counts_sorted[0] == 3 and counts_sorted[1] == 2:
        return (5, [ranks_by_group[0], ranks_by_group[1]])
    if is_flush:
        return (4, sorted(ranks, reverse=True))
    if is_straight:
        return (3, [straight_high])
    if counts_sorted[0] == 3:
        trips = ranks_by_group[0]
        kickers = sorted([r for r in ranks if r != trips], reverse=True)
        return (2, [trips] + kickers)
    if counts_sorted[0] == 2 and counts_sorted[1] == 2:
        high_pair, low_pair = sorted([ranks_by_group[0], ranks_by_group[1]], reverse=True)
        kicker = max([r for r in ranks if r not in (high_pair, low_pair)])
        return (1, [high_pair, low_pair, kicker])
    if counts_sorted[0] == 2:
        pair = ranks_by_group[0]
        kickers = sorted([r for r in ranks if r != pair], reverse=True)
        return (0, [pair] + kickers)
    return (-1, sorted(ranks, reverse=True))

# ==========================
# Tema / stilovi
# ==========================
DARK = {
    'bg': '#0f1224',
    'panel': '#171a2e',
    'muted': '#9aa3b2',
    'fg': '#e8ecf1',
    'accent': '#6c9ef8',
    'accent2': '#9b6cf8',
    'danger': '#f06292',
    'success': '#6ee7a8',
    'warning': '#f2c94c',
    'border': '#272a41',
}
LIGHT = {
    'bg': '#f7f9fc',
    'panel': '#ffffff',
    'muted': '#6b7280',
    'fg': '#0f172a',
    'accent': '#2563eb',
    'accent2': '#7c3aed',
    'danger': '#e11d48',
    'success': '#059669',
    'warning': '#b45309',
    'border': '#e5e7eb',
}

RED_SUITS = {'♥','♦'}

class Theme:
    def __init__(self, root, palette):
        self.root = root
        self.p = palette
        self.style = ttk.Style(root)
        try:
            self.style.theme_use('clam')
        except:
            pass
        self.apply()

    def apply(self):
        p = self.p
        self.root.configure(bg=p['bg'])
        s = self.style
        s.configure('TFrame', background=p['bg'])
        s.configure('Panel.TFrame', background=p['panel'])
        s.configure('TLabel', background=p['bg'], foreground=p['fg'], font=('Segoe UI', 11))
        s.configure('Muted.TLabel', background=p['bg'], foreground=p['muted'])
        s.configure('Title.TLabel', background=p['bg'], foreground=p['fg'], font=('Segoe UI Semibold', 22))
        s.configure('Tiny.TLabel', background=p['panel'], foreground=p['muted'], font=('Segoe UI', 9))
        s.configure('Badge.TLabel', background=p['panel'], foreground=p['fg'], font=('Segoe UI', 9, 'bold'))

        s.configure('TButton', font=('Segoe UI', 11, 'bold'), padding=10, background=p['panel'])
        s.map('TButton', background=[('active', p['accent'])], foreground=[('active', '#0b1022')])
        s.configure('Accent.TButton', background=p['accent'], foreground='#ffffff')
        s.configure('Ghost.TButton', background=p['panel'], foreground=p['fg'], relief='flat')
        s.configure('Danger.TButton', background=p['danger'], foreground='#ffffff')

        s.configure('Card.TFrame', background=p['panel'])
        s.configure('CardRaised.TFrame', background=p['panel'])
        s.configure('Status.TLabel', background=p['panel'], foreground=p['muted'])
        s.configure('Separator', background=p['border'])

# Kartica za prikaz jedne karte
class CardView(ttk.Frame):
    def __init__(self, master, card, selectable=False, selected=False, on_toggle=None, palette=DARK):
        super().__init__(master, style='Card.TFrame', padding=6)
        self.card = card
        self.selectable = selectable
        self.selected = selected
        self.on_toggle = on_toggle
        self.palette = palette

        r, s = card
        is_red = s in RED_SUITS
        fg = '#ff7a8a' if is_red else self.palette['fg']

        outer = ttk.Frame(self, style='Card.TFrame')
        outer.pack()
        # shadow
        self.shadow = tk.Frame(outer, bg='#1a1a1a', width=78, height=108)
        self.shadow.pack()
        self.shadow.pack_propagate(False)
        self.card_bg = '#1f2342' if self.palette is DARK else '#ffffff'
        self.inner = tk.Frame(self.shadow, bg=self.card_bg, bd=0, highlightbackground=self.palette['border'], highlightthickness=1)
        self.inner.place(x=2, y=2, width=74, height=104)

        # sadržaj karte
        self.rank = tk.Label(self.inner, text=r, fg=fg, bg=self.card_bg, font=('Segoe UI', 18, 'bold'))
        self.suit = tk.Label(self.inner, text=s, fg=fg, bg=self.card_bg, font=('Segoe UI', 16))
        self.rank.place(relx=0.5, rely=0.35, anchor='center')
        self.suit.place(relx=0.5, rely=0.65, anchor='center')

        if selectable:
            for w in (self, self.shadow, self.inner, self.rank, self.suit):
                w.bind('<Button-1>', self.toggle)
                w.bind('<Enter>', lambda e: self._hover(True))
                w.bind('<Leave>', lambda e: self._hover(False))
            self.update_selected()

    def _hover(self, on):
        # lagani "lift"
        try:
            y = 0 if not on else -2
            self.place_configure(rely=self.place_info().get('rely', None))
        except Exception:
            pass
        self.inner.configure(highlightbackground=self.palette['accent'] if on else (self.palette['accent'] if self.selected else self.palette['border']))

    def update_selected(self):
        if not self.selectable:
            return
        border = self.palette['accent'] if self.selected else self.palette['border']
        self.inner.configure(highlightbackground=border)

    def toggle(self, *_):
        if not self.selectable:
            return
        self.selected = not self.selected
        self.update_selected()
        if self.on_toggle:
            self.on_toggle(self)

# ==========================
# Aplikacija
# ==========================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.progress = load_progress()
        self.theme_name = self.progress['settings']['theme']
        self.palette = DARK if self.theme_name=='dark' else LIGHT
        self.theme = Theme(self, self.palette)

        self.title('Karte: Blackjack & Poker')
        self.geometry('1100x720')
        self.minsize(940, 620)

        self.deck = None

        # Header / navbar
        self.header = ttk.Frame(self, style='Panel.TFrame', padding=(14,10))
        self.header.pack(fill='x')

        left = ttk.Frame(self.header, style='Panel.TFrame')
        left.pack(side='left')
        ttk.Label(left, text='Karte: Blackjack & Poker', style='Title.TLabel').pack(side='left')
        ttk.Label(left, text=' v2', style='Badge.TLabel').pack(side='left', padx=(6,0))

        right = ttk.Frame(self.header, style='Panel.TFrame')
        right.pack(side='right')
        self.lbl_bank = ttk.Label(right, text='', style='Muted.TLabel')
        self.lbl_bank.pack(side='right', padx=10)
        ttk.Button(right, text='🎲 Statistika', style='Ghost.TButton', command=self.show_stats).pack(side='right', padx=6)
        ttk.Button(right, text='🗑 Reset', style='Ghost.TButton', command=self.reset_progress).pack(side='right', padx=6)
        ttk.Button(right, text='🌓 Tema', style='Ghost.TButton', command=self.toggle_theme).pack(side='right', padx=6)
        ttk.Button(right, text='🔊', style='Ghost.TButton', command=self.toggle_sound).pack(side='right', padx=6)
        ttk.Button(right, text='💾 Spremi', style='Ghost.TButton', command=self.save_now).pack(side='right', padx=6)

        # Središnje područje
        self.container = ttk.Frame(self, padding=16)
        self.container.pack(fill='both', expand=True)

        # Status bar
        self.statusbar = ttk.Frame(self, style='Panel.TFrame')
        self.statusbar.pack(fill='x')
        self.status_lbl = ttk.Label(self.statusbar, text='Dobrodošli! Pritisni T za promjenu teme.', style='Status.TLabel', padding=8)
        self.status_lbl.pack(side='left')

        self.show_main_menu()
        self.update_bank_label()
        self.protocol('WM_DELETE_WINDOW', self.on_quit)

        # Tipkovničke kratice
        self.bind('<KeyPress-n>', lambda e: self.try_call('bj_new_hand','pk_new_hand'))
        self.bind('<KeyPress-h>', lambda e: self.try_call('bj_hit'))
        self.bind('<KeyPress-s>', lambda e: self.try_call('bj_stand'))
        self.bind('<KeyPress-d>', lambda e: self.try_call('pk_draw'))
        self.bind('<KeyPress-f>', lambda e: self.try_call('pk_showdown'))
        self.bind('<Escape>', lambda e: self.show_main_menu())
        self.bind('<KeyPress-t>', lambda e: self.toggle_theme())

    # ---- utils ----
    def sound(self, freq=600, dur=80):
        if not self.progress['settings'].get('sounds', True):
            return
        try:
            if sys.platform.startswith('win'):
                import winsound
                winsound.Beep(freq, dur)
            else:
                self.bell()
        except Exception:
            pass

    def toggle_sound(self):
        s = self.progress['settings']['sounds'] = not self.progress['settings']['sounds']
        self.set_status('Zvukovi: ' + ('ON' if s else 'OFF'))
        save_progress(self.progress)

    def toggle_theme(self):
        self.theme_name = 'light' if self.theme_name=='dark' else 'dark'
        self.progress['settings']['theme'] = self.theme_name
        self.palette = DARK if self.theme_name=='dark' else LIGHT
        self.theme = Theme(self, self.palette)
        # Re-render ekrana
        self.show_main_menu()
        self.update_bank_label()
        self.set_status('Tema promijenjena.')
        save_progress(self.progress)

    def update_bank_label(self):
        bj = self.progress['blackjack']
        pk = self.progress['poker']
        self.lbl_bank.config(text=(
            f"Bankroll: {self.progress['bankroll']}  |  "
            f"BJ W/L/P: {bj['wins']}/{bj['losses']}/{bj['pushes']}  |  "
            f"Poker W/L/T: {pk['wins']}/{pk['losses']}/{pk['ties']}"
        ))

    def set_status(self, text):
        self.status_lbl.config(text=text)

    def clear_container(self):
        for w in self.container.winfo_children():
            w.destroy()

    def save_now(self):
        save_progress(self.progress)
        self.set_status('Napredak spremljen.')
        self.sound(800, 60)

    def reset_progress(self):
        if messagebox.askyesno('Reset', 'Sigurno želite resetirati bankroll i statistiku?'):
            self.progress = DEFAULT_PROGRESS.copy()
            self.progress['settings'] = DEFAULT_PROGRESS['settings'].copy()
            save_progress(self.progress)
            self.update_bank_label()
            self.set_status('Resetirano.')
            self.show_main_menu()

    def on_quit(self):
        save_progress(self.progress)
        self.destroy()

    def try_call(self, *names):
        for n in names:
            if hasattr(self, n):
                try:
                    getattr(self, n)()
                    return
                except TypeError:
                    pass

    # ---- glavni izbornik ----
    def show_main_menu(self):
        self.clear_container()
        wrap = ttk.Frame(self.container)
        wrap.place(relx=0.5, rely=0.5, anchor='center')

        ttk.Label(wrap, text='Odaberite igru', style='Title.TLabel').pack(pady=(0,8))
        ttk.Label(wrap, text='Vaš napredak se sprema automatski. Kratice: N/H/S/D/F, T (tema), ESC (natrag)', style='Muted.TLabel').pack(pady=(0,14))

        row = ttk.Frame(wrap)
        row.pack()
        ttk.Button(row, text='🂡  Blackjack', style='Accent.TButton', command=self.start_blackjack).pack(side='left', padx=8, ipadx=10)
        ttk.Button(row, text='🃏  Poker (5-Card Draw)', style='Accent.TButton', command=self.start_poker).pack(side='left', padx=8, ipadx=10)

    # ==========================
    # Blackjack
    # ==========================
    def start_blackjack(self):
        self.clear_container()
        self.deck = Deck()

        top = ttk.Frame(self.container)
        top.pack(fill='x', pady=(0,8))
        ttk.Button(top, text='⟵ Natrag', style='Ghost.TButton', command=self.show_main_menu).pack(side='left')
        ttk.Button(top, text='🎲 Statistika', style='Ghost.TButton', command=self.show_stats).pack(side='left', padx=6)

        bet_box = ttk.Frame(top)
        bet_box.pack(side='right')
        ttk.Label(bet_box, text='Ulog', style='Muted.TLabel').pack(side='left', padx=(0,6))
        self.bet_var = tk.IntVar(value=self.progress['settings'].get('default_bet', 50))
        self.bet_entry = ttk.Entry(bet_box, width=8, textvariable=self.bet_var)
        self.bet_entry.pack(side='left', padx=(0,6))
        # slider + čipke
        self.bet_scale = ttk.Scale(bet_box, from_=1, to=max(1000, self.progress['bankroll']), orient='horizontal', command=lambda v: self.bet_var.set(int(float(v))))
        self.bet_scale.set(self.bet_var.get())
        self.bet_scale.pack(side='left', padx=(0,6), ipadx=30)
        chips = ttk.Frame(bet_box)
        chips.pack(side='left')
        for c in (10,25,50,100):
            ttk.Button(chips, text=f'+{c}', style='Ghost.TButton', command=lambda x=c: self.add_chip(x)).pack(side='left', padx=2)

        self.bj_status = ttk.Label(self.container, text='Postavite ulog i kliknite "Nova ruka" (N).', style='Muted.TLabel')
        self.bj_status.pack(pady=6)

        table = ttk.Frame(self.container, style='Panel.TFrame', padding=16)
        table.pack(fill='both', expand=True)

        # dealer
        d_box = ttk.Frame(table)
        d_box.pack(pady=8)
        ttk.Label(d_box, text='Djelitelj', font=('Segoe UI Semibold', 14)).pack(anchor='center', pady=(0,4))
        self.dealer_cards_area = ttk.Frame(d_box)
        self.dealer_cards_area.pack()
        self.dealer_total_lbl = ttk.Label(d_box, text='', style='Muted.TLabel')
        self.dealer_total_lbl.pack(pady=(4,0))

        # player
        p_box = ttk.Frame(table)
        p_box.pack(pady=8)
        ttk.Label(p_box, text='Igrač', font=('Segoe UI Semibold', 14)).pack(anchor='center', pady=(0,4))
        self.player_cards_area = ttk.Frame(p_box)
        self.player_cards_area.pack()
        self.player_total_lbl = ttk.Label(p_box, text='', style='Muted.TLabel')
        self.player_total_lbl.pack(pady=(4,0))

        controls = ttk.Frame(self.container)
        controls.pack(pady=8)
        ttk.Button(controls, text='Nova ruka (N)', style='Accent.TButton', command=self.bj_new_hand).grid(row=0, column=0, padx=6)
        self.btn_hit = ttk.Button(controls, text='Uzimaj (H)', command=self.bj_hit, state='disabled')
        self.btn_hit.grid(row=0, column=1, padx=6)
        self.btn_stand = ttk.Button(controls, text='Stani (S)', command=self.bj_stand, state='disabled')
        self.btn_stand.grid(row=0, column=2, padx=6)

        self.bj_player = []
        self.bj_dealer = []
        self.bj_active = False

    def add_chip(self, amount):
        self.bet_var.set(max(1, self.bet_var.get() + amount))
        try:
            self.bet_scale.set(self.bet_var.get())
        except Exception:
            pass

    def render_cards(self, parent, cards, hide_second=False):
        for w in parent.winfo_children():
            w.destroy()
        for i, c in enumerate(cards):
            show = c
            if hide_second and i==1 and self.bj_active:
                show = ('?', '?')
            cv = CardView(parent, show, palette=self.palette)
            cv.pack(side='left', padx=6)

    def bj_card_value(self, card):
        r, _ = card
        if r in ['J','Q','K']:
            return 10
        if r == 'A':
            return 11
        return int(r)

    def bj_hand_value(self, cards):
        total = sum(self.bj_card_value(c) for c in cards)
        aces = sum(1 for c in cards if c[0]=='A')
        while total > 21 and aces:
            total -= 10
            aces -= 1
        return total

    def bj_refresh(self, hide_dealer_hole=True):
        self.render_cards(self.dealer_cards_area, self.bj_dealer, hide_second=hide_dealer_hole)
        self.render_cards(self.player_cards_area, self.bj_player, hide_second=False)
        self.player_total_lbl.config(text=(f"= {self.bj_hand_value(self.bj_player)}" if self.bj_player else ''))
        d_text = '?' if (hide_dealer_hole and self.bj_active) else f"= {self.bj_hand_value(self.bj_dealer)}"
        self.dealer_total_lbl.config(text=(d_text if self.bj_dealer else ''))

    def deal_seq(self, seq, done):
        # seq: lista ('p' or 'd') kamo dodati kartu
        if not seq:
            done()
            return
        who = seq.pop(0)
        if who=='p':
            self.bj_player.append(self.deck.draw())
        else:
            self.bj_dealer.append(self.deck.draw())
        self.bj_refresh(hide_dealer_hole=True)
        self.sound(700, 40)
        self.after(140, lambda: self.deal_seq(seq, done))

    def bj_new_hand(self):
        bet = max(1, int(self.bet_var.get()))
        self.progress['settings']['default_bet'] = bet
        if self.progress['bankroll'] < bet:
            messagebox.showwarning('Ulog', 'Nemate dovoljno sredstava.')
            return
        self.progress['bankroll'] -= bet
        self.current_bet = bet
        self.update_bank_label()

        if len(self.deck.cards) < 10:
            self.deck = Deck()

        self.bj_active = True
        self.bj_player = []
        self.bj_dealer = []
        self.btn_hit.config(state='disabled')
        self.btn_stand.config(state='disabled')
        self.bj_status.config(text=f'Dijeljenje… Ulog: {bet}')

        # animirano dijeljenje: P, D, P, D
        seq = ['p','d','p','d']
        self.deal_seq(seq, done=self.bj_after_deal)

    def bj_after_deal(self):
        self.btn_hit.config(state='normal')
        self.btn_stand.config(state='normal')
        self.bj_status.config(text='Ruka u tijeku.')
        self.bj_refresh(hide_dealer_hole=True)
        if self.bj_hand_value(self.bj_player) == 21:
            self.bj_stand()

    def bj_hit(self):
        if not self.bj_active:
            return
        self.bj_player.append(self.deck.draw())
        self.bj_refresh(hide_dealer_hole=True)
        val = self.bj_hand_value(self.bj_player)
        self.set_status(f'Igrač: {val}')
        self.sound(800, 40)
        if val > 21:
            self.bj_finish('Izgorjeli ste! Gubitak.')

    def bj_stand(self):
        if not self.bj_active:
            return
        # otkrij rupu nakon kratke pauze
        def dealer_play():
            while self.bj_hand_value(self.bj_dealer) < 17:
                self.bj_dealer.append(self.deck.draw())
                self.bj_refresh(hide_dealer_hole=False)
                self.sound(650, 35)
                self.update()
                self.after(150)
            self.bj_refresh(hide_dealer_hole=False)

            player_val = self.bj_hand_value(self.bj_player)
            dealer_val = self.bj_hand_value(self.bj_dealer)

            if dealer_val > 21 or player_val > dealer_val:
                win = self.current_bet * 2
                self.progress['bankroll'] += win
                self.progress['blackjack']['wins'] += 1
                result = f'Pobjeda! +{win - self.current_bet}'
                self.sound(900, 120)
            elif player_val == dealer_val:
                self.progress['bankroll'] += self.current_bet
                self.progress['blackjack']['pushes'] += 1
                result = 'Neriješeno (push). Ulog vraćen.'
                self.sound(700, 100)
            else:
                self.progress['blackjack']['losses'] += 1
                result = 'Gubitak.'
                self.sound(400, 140)

            self.progress['blackjack']['hands'] += 1
            self.update_bank_label()
            save_progress(self.progress)
            self.bj_finish(result)

        self.bj_status.config(text='Dealer igra…')
        self.after(250, dealer_play)

    def bj_finish(self, msg):
        self.bj_active = False
        self.btn_hit.config(state='disabled')
        self.btn_stand.config(state='disabled')
        self.bj_status.config(text=msg + '  —  "Nova ruka" (N) za nastavak.')
        self.set_status('')
        self.bj_refresh(hide_dealer_hole=False)

    # ==========================
    # Poker 5-Card Draw
    # ==========================
    def start_poker(self):
        self.clear_container()
        self.deck = Deck()

        top = ttk.Frame(self.container)
        top.pack(fill='x', pady=(0,8))
        ttk.Button(top, text='⟵ Natrag', style='Ghost.TButton', command=self.show_main_menu).pack(side='left')
        ttk.Button(top, text='🎲 Statistika', style='Ghost.TButton', command=self.show_stats).pack(side='left', padx=6)

        bet_box = ttk.Frame(top)
        bet_box.pack(side='right')
        ttk.Label(bet_box, text='Ulog', style='Muted.TLabel').pack(side='left', padx=(0,6))
        self.pk_bet_var = tk.IntVar(value=self.progress['settings'].get('default_bet', 50))
        self.pk_bet_entry = ttk.Entry(bet_box, width=8, textvariable=self.pk_bet_var)
        self.pk_bet_entry.pack(side='left', padx=(0,6))
        self.pk_bet_scale = ttk.Scale(bet_box, from_=1, to=max(1000, self.progress['bankroll']), orient='horizontal', command=lambda v: self.pk_bet_var.set(int(float(v))))
        self.pk_bet_scale.set(self.pk_bet_var.get())
        self.pk_bet_scale.pack(side='left', padx=(0,6), ipadx=30)
        chips = ttk.Frame(bet_box)
        chips.pack(side='left')
        for c in (10,25,50,100):
            ttk.Button(chips, text=f'+{c}', style='Ghost.TButton', command=lambda x=c: self.add_pk_chip(x)).pack(side='left', padx=2)

        self.pk_status = ttk.Label(self.container, text='Postavite ulog i kliknite "Nova ruka" (N).', style='Muted.TLabel')
        self.pk_status.pack(pady=6)

        table = ttk.Frame(self.container, style='Panel.TFrame', padding=16)
        table.pack(fill='both', expand=True)

        # Dealer
        d_box = ttk.Frame(table)
        d_box.pack(pady=8)
        ttk.Label(d_box, text='Diler', font=('Segoe UI Semibold', 14)).pack(anchor='center', pady=(0,4))
        self.pk_dealer_area = ttk.Frame(d_box)
        self.pk_dealer_area.pack()

        # Player
        p_box = ttk.Frame(table)
        p_box.pack(pady=8)
        ttk.Label(p_box, text='Igrač', font=('Segoe UI Semibold', 14)).pack(anchor='center', pady=(0,4))
        self.pk_player_area = ttk.Frame(p_box)
        self.pk_player_area.pack()

        controls = ttk.Frame(self.container)
        controls.pack(pady=8)
        ttk.Button(controls, text='Nova ruka (N)', style='Accent.TButton', command=self.pk_new_hand).grid(row=0, column=0, padx=6)
        self.btn_draw = ttk.Button(controls, text='Zamijeni odabrane (D)', command=self.pk_draw, state='disabled')
        self.btn_draw.grid(row=0, column=1, padx=6)
        self.btn_show = ttk.Button(controls, text='Showdown (F)', command=self.pk_showdown, state='disabled')
        self.btn_show.grid(row=0, column=2, padx=6)

        self.pk_selected = set()
        self.pk_player = []
        self.pk_dealer = []
        self.pk_phase = 'idle'

    def add_pk_chip(self, amount):
        self.pk_bet_var.set(max(1, self.pk_bet_var.get() + amount))
        try:
            self.pk_bet_scale.set(self.pk_bet_var.get())
        except Exception:
            pass

    def pk_render(self):
        for w in self.pk_dealer_area.winfo_children():
            w.destroy()
        if self.pk_phase in ('idle','deal','draw_wait'):
            for _ in range(5):
                CardView(self.pk_dealer_area, ('?','?'), palette=self.palette).pack(side='left', padx=6)
        else:
            for c in self.pk_dealer:
                CardView(self.pk_dealer_area, c, palette=self.palette).pack(side='left', padx=6)

        for w in self.pk_player_area.winfo_children():
            w.destroy()
        for idx, c in enumerate(self.pk_player):
            selectable = (self.pk_phase=='draw_wait')
            selected = (idx in self.pk_selected)
            def _toggle(view, i=idx):
                if self.pk_phase=='draw_wait':
                    if i in self.pk_selected:
                        self.pk_selected.remove(i)
                    else:
                        self.pk_selected.add(i)
                    self.pk_render()
            CardView(self.pk_player_area, c, selectable=selectable, selected=selected, on_toggle=_toggle, palette=self.palette).pack(side='left', padx=6)

    def pk_new_hand(self):
        bet = max(1, int(self.pk_bet_var.get()))
        self.progress['settings']['default_bet'] = bet
        if self.progress['bankroll'] < bet:
            messagebox.showwarning('Ulog', 'Nemate dovoljno sredstava.')
            return
        self.progress['bankroll'] -= bet
        self.pk_current_bet = bet
        self.update_bank_label()

        if len(self.deck.cards) < 15:
            self.deck = Deck()
        self.pk_player = []
        self.pk_dealer = []
        self.pk_selected = set()
        self.pk_phase = 'deal'
        self.btn_draw.config(state='disabled')
        self.btn_show.config(state='disabled')
        self.pk_status.config(text=f'Dijeljenje… Ulog: {bet}')

        seq = ['p','d','p','d','p','d','p','d','p','d']
        self.pk_deal_seq(seq, done=self.pk_after_deal)

    def pk_deal_seq(self, seq, done):
        if not seq:
            done()
            return
        who = seq.pop(0)
        if who=='p':
            self.pk_player.append(self.deck.draw())
        else:
            self.pk_dealer.append(self.deck.draw())
        self.pk_render()
        self.sound(700, 40)
        self.after(120, lambda: self.pk_deal_seq(seq, done))

    def pk_after_deal(self):
        self.pk_phase = 'draw_wait'
        self.btn_draw.config(state='normal')
        self.btn_show.config(state='disabled')
        self.pk_status.config(text='Kliknite na karte koje mijenjate pa "Zamijeni odabrane" (D).')
        self.pk_render()

    def pk_draw(self):
        if self.pk_phase != 'draw_wait':
            return
        new_hand = []
        for i in range(5):
            if i in self.pk_selected:
                new_hand.append(self.deck.draw())
            else:
                new_hand.append(self.pk_player[i])
        self.pk_player = new_hand

        # jednostavna AI dilera
        level, _ = hand_rank_5(self.pk_dealer)
        dealer_selected = set()
        if level <= 0:
            counts = {}
            for idx,(r, s) in enumerate(self.pk_dealer):
                rv = RANK_VALUES[r]
                counts[rv] = counts.get(rv, []) + [idx]
            kept = set()
            for rv, idxs in counts.items():
                if len(idxs) >= 2:
                    kept.update(idxs)
            if not kept:
                order = sorted(list(enumerate(self.pk_dealer)), key=lambda x:RANK_VALUES[x[1][0]], reverse=True)
                kept = {order[0][0], order[1][0]}
            for i in range(5):
                if i not in kept:
                    dealer_selected.add(i)
        new_d = []
        for i in range(5):
            if i in dealer_selected:
                new_d.append(self.deck.draw())
            else:
                new_d.append(self.pk_dealer[i])
        self.pk_dealer = new_d

        self.pk_phase = 'showdown_ready'
        self.btn_draw.config(state='disabled')
        self.btn_show.config(state='normal')
        self.pk_status.config(text='Spremno za Showdown (F).')
        self.pk_selected = set()
        self.sound(800, 60)
        self.pk_render()

    def pk_showdown(self):
        if self.pk_phase not in ('showdown_ready','draw_wait'):
            return
        self.pk_phase = 'showdown'
        self.pk_render()

        p_rank = hand_rank_5(self.pk_player)
        d_rank = hand_rank_5(self.pk_dealer)

        def cmp(a,b):
            if a[0] != b[0]:
                return 1 if a[0] > b[0] else -1
            for x,y in zip(a[1], b[1]):
                if x!=y:
                    return 1 if x>y else -1
            return 0

        res = cmp(p_rank, d_rank)
        msg = f"Vi: {POKER_RANK_NAMES[p_rank[0]]} | Diler: {POKER_RANK_NAMES[d_rank[0]]} — "
        if res > 0:
            win = self.pk_current_bet * 2
            self.progress['bankroll'] += win
            self.progress['poker']['wins'] += 1
            outcome = f'Pobijedili ste! +{win - self.pk_current_bet}'
            self.sound(900, 120)
        elif res < 0:
            self.progress['poker']['losses'] += 1
            outcome = 'Izgubili ste.'
            self.sound(400, 140)
        else:
            self.progress['bankroll'] += self.pk_current_bet
            self.progress['poker']['ties'] += 1
            outcome = 'Neriješeno. Ulog vraćen.'
            self.sound(700, 100)
        self.progress['poker']['hands'] += 1
        self.update_bank_label()
        save_progress(self.progress)

        self.pk_status.config(text=msg + outcome + '  —  "Nova ruka" (N) za nastavak.')

    # ==========================
    # Statistika
    # ==========================
    def show_stats(self):
        bj = self.progress['blackjack']
        pk = self.progress['poker']
        def ratio(w,l,h):
            t = max(1, w+l+h)
            return f"{(w/t)*100:.1f}%"
        winrate_bj = ratio(bj['wins'], bj['losses'], bj['pushes'])
        winrate_pk = ratio(pk['wins'], pk['losses'], pk['ties'])

        w = tk.Toplevel(self)
        w.title('Statistika')
        w.transient(self)
        w.grab_set()
        Theme(w, self.palette)  # primijeni temu
        frm = ttk.Frame(w, padding=16)
        frm.pack(fill='both', expand=True)
        ttk.Label(frm, text='Statistika', style='Title.TLabel').pack(anchor='w', pady=(0,8))
        ttk.Separator(frm).pack(fill='x', pady=8)

        def row(parent, title, data):
            box = ttk.Frame(parent)
            box.pack(fill='x', pady=6)
            ttk.Label(box, text=title).pack(side='left')
            ttk.Label(box, text=data, style='Muted.TLabel').pack(side='right')

        row(frm, 'Bankroll', str(self.progress['bankroll']))
        row(frm, 'Blackjack — ruke', str(bj['hands']))
        row(frm, 'Blackjack — W/L/P', f"{bj['wins']}/{bj['losses']}/{bj['pushes']}  •  WinRate: {winrate_bj}")
        row(frm, 'Poker — ruke', str(pk['hands']))
        row(frm, 'Poker — W/L/T', f"{pk['wins']}/{pk['losses']}/{pk['ties']}  •  WinRate: {winrate_pk}")

        ttk.Separator(frm).pack(fill='x', pady=10)
        ttk.Button(frm, text='Zatvori', style='Accent.TButton', command=w.destroy).pack(anchor='e')

# ==========================
# Pokretanje
# ==========================
if __name__ == '__main__':
    app = App()
    app.mainloop()
