import tkinter as tk
from tkinter import ttk, messagebox
import random

from theory import (
    NOTES,
    NOTE_TO_INDEX,
    DEFAULT_TUNINGS,
    BASE_MIDI,
    INTERVAL_NAMES,
    CHORD_QUALITIES,
    ALL_CHORD_NAMES,
    ALL_ARPEGGIO_NAMES,
    midi_to_freq,
    chord_notes,
    chord_notes_from_name,
    arpeggio_to_chord_name,
    detect_chord_from_pitch_classes,
)

from audio import AUDIO_AVAILABLE, play_note_midi as audio_play_note_midi

STUDY_MODULES = ["Intervals", "Chords", "Arpeggios", "Scales", "Pitch Training"]

class GuitarPracticeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Guitar Practice App")
        self.root.geometry("1150x620")
        self.root.minsize(950, 520)
        self.root.configure(bg="#20232a")

         # new: customize placeholder shown?
        self.customize_info_shown = False

        # -------- shared state --------
        self.main_frame = None
        self.study_frame = None
        self.neck_canvas = None
        self.bottom_frame = None
        self.middle_frame = None  # holds quiz settings + MC/draw content

        # fretboard geometry
        self.fret_count = 12
        self.left_margin = 0
        self.right_margin = 0
        self.top_margin = 0
        self.bottom_margin = 0
        self.board_left = 0
        self.string_top = 0
        self.string_bottom = 0
        self.string_ys = []
        self.tuner_region_width = 80

        # fret markers
        self.single_fret_markers = [3, 5, 7, 9, 15, 17, 19, 21]
        self.double_fret_markers = [12, 24]

        # tuning widgets
        self.string_tuning_vars = []
        self.string_freq_labels = []
        self.tuner_windows = []

        # interval / chord dots [(string, fret)]
        self.interval_dots = []

        # explore points (for Interval explore)
        self.explore_points = []

        # chord explore state
        self.chord_explore_notes = []  # list of dicts with string, fret, midi, pc, name

        # draw-mode quiz state
        self.draw_mode_active = False
        self.draw_target = None     # dict describing current draw question
        self.draw_points = []       # [(string, fret)] clicked during draw mode

        # UI state
        self.show_note_names = tk.BooleanVar(value=False)
        self.play_sound = tk.BooleanVar(value=False)

        # Intervals direction: Ascending / Descending
        self.interval_direction_var = tk.StringVar(value="Ascending")

        # quiz UI options
        self.quiz_type_var = tk.StringVar(value="Multiple Choice")
        self.range_frets_var = tk.IntVar(value=5)
        self.timer_var = tk.StringVar(value="10.0")   # answer time in seconds
        self.reset_delay_var = tk.StringVar(value="1.5")  # delay before next pair
        self.reveal_delay_var = tk.StringVar(value="5.0")

        # SFX toggle (tick, ker-plunk, chime)  ---> default OFF
        self.sfx_enabled = tk.BooleanVar(value=False)

        # number of questions in a quiz run
        self.num_questions_var = tk.IntVar(value=10)

        self.current_module_index = 0
        self.mode = "quiz"  # "quiz" or "explore"

        # quiz running / timers
        self.quiz_running = False
        self.flashcard_running = False  # reserved for future
        self.current_correct_answer = None
        self.mc_timer_id = None
        self.mc_countdown_id = None
        self.mc_time_left = 0.0
        self.tick_step_index = None

        # score tracking
        self.score_correct = 0
        self.score_total = 0

        # references to dynamic widgets
        self.quiz_tab_button = None
        self.explore_tab_button = None
        self.quiz_settings_toggle = None
        self.quiz_settings_frame = None
        self.quiz_settings_visible = False
        self.module_label = None
        self.result_label = None      # bottom bar message (Explore, etc.)
        self.timer_label = None
        self.score_label = None
        self.quiz_feedback_label = None  # quiz feedback above fretboard
        self.mc_labels = []  # multiple choice options as labels
        self.reset_delay_spin = None
        self.begin_label = None
        self.fret_var = tk.IntVar(value=12)
        self.interval_dir_label = None
        self.interval_dir_spin = None

        # audio flags
        self.audio_available = AUDIO_AVAILABLE
        self.warned_no_audio = False

        # build UI
        self.build_home()

        # Explore mode settings
        self.explore_settings_visible = False
        self.explore_settings_frame = None
        self.explore_mode_type = tk.StringVar(value="Draw")  # "Name" or "Draw"
        self.explore_selected_root = tk.StringVar(value=None)
        self.explore_selected_quality = tk.StringVar(value=None)
        self.explore_shape_var = tk.StringVar(value="C shape")  # CAGED shape selector

    # ---------------- Home screen ----------------

    def build_home(self):
        if self.main_frame:
            self.main_frame.destroy()
        if self.study_frame:
            self.study_frame.pack_forget()

        self.main_frame = tk.Frame(self.root, bg="#20232a")
        self.main_frame.pack(expand=True, fill="both")

        title = tk.Label(
            self.main_frame,
            text="Guitar Practice",
            font=("Helvetica", 26, "bold"),
            fg="#f5f5f5",
            bg="#20232a"
        )
        title.pack(pady=(30, 5))

        subtitle = tk.Label(
            self.main_frame,
            text="Train intervals, chords, scales and more on an interactive fretboard.",
            font=("Helvetica", 11),
            fg="#b0b3c1",
            bg="#20232a"
        )
        subtitle.pack(pady=(0, 25))

        cards_frame = tk.Frame(self.main_frame, bg="#20232a")
        cards_frame.pack()

        card_style = dict(bg="#2c2f38", padx=18, pady=14)

        # Helper to make label-like buttons
        def make_clickable_label(parent, text, command, font=("Helvetica", 11, "bold")):
            lbl = tk.Label(
                parent,
                text=text,
                font=font,
                bg="#f2f2f2",
                fg="#000000",
                padx=16,
                pady=6,
                bd=1,
                relief="raised",
                cursor="hand2"
            )
            lbl.bind("<Button-1>", lambda _e: command())
            lbl.bind("<Enter>", lambda _e: lbl.config(relief="sunken"))
            lbl.bind("<Leave>", lambda _e: lbl.config(relief="raised"))
            return lbl

        # Study card
        study_card = tk.Frame(cards_frame, **card_style)
        study_card.grid(row=0, column=0, padx=20)

        header = tk.Frame(study_card, bg="#2c2f38")
        header.pack(fill="x")

        header_label = tk.Label(
            header,
            text="Study",
            font=("Helvetica", 16, "bold"),
            fg="#f5f5f5",
            bg="#2c2f38"
        )
        header_label.pack(side="left")

        self.study_toggle_icon = tk.Label(
            header,
            text="▾",
            font=("Helvetica", 14),
            fg="#f5f5f5",
            bg="#2c2f38"
        )
        self.study_toggle_icon.pack(side="right")

        header.bind("<Button-1>", self.toggle_study_options_event)
        header_label.bind("<Button-1>", self.toggle_study_options_event)
        self.study_toggle_icon.bind("<Button-1>", self.toggle_study_options_event)

        self.study_content = tk.Frame(study_card, bg="#2c2f38")
        self.study_options_visible = False

        sub_lbl_style = {
            "font": ("Helvetica", 11),
            "bg": "#f2f2f2",
            "fg": "#000000",
            "anchor": "w",
            "padx": 10,
            "pady": 4,
            "bd": 1,
            "relief": "raised",
            "cursor": "hand2",
            "width": 18,
        }

        for mod in STUDY_MODULES:
            lbl = tk.Label(self.study_content, text=mod, **sub_lbl_style)
            lbl.pack(fill="x", pady=2)
            lbl.bind("<Button-1>", lambda _e, m=mod: self.open_study_module(m))
            lbl.bind("<Enter>", lambda e, l=lbl: l.config(relief="sunken"))
            lbl.bind("<Leave>", lambda e, l=lbl: l.config(relief="raised"))

        # Play card
        play_card = tk.Frame(cards_frame, **card_style)
        play_card.grid(row=0, column=1, padx=20)

        tk.Label(
            play_card,
            text="Play",
            font=("Helvetica", 16, "bold"),
            fg="#f5f5f5",
            bg="#2c2f38"
        ).pack(pady=(0, 10))

        make_clickable_label(
            play_card,
            text="Open Play Mode",
            command=self.open_play,
            font=("Helvetica", 11, "bold")
        ).pack()

        # Customize card
        custom_card = tk.Frame(cards_frame, **card_style)
        custom_card.grid(row=0, column=2, padx=20)

        tk.Label(
            custom_card,
            text="Customize Your Guitar",
            font=("Helvetica", 16, "bold"),
            fg="#f5f5f5",
            bg="#2c2f38"
        ).pack(pady=(0, 10))

        make_clickable_label(
            custom_card,
            text="Open Customizer",
            command=self.open_customize,
            font=("Helvetica", 11, "bold")
        ).pack()

    def toggle_study_options_event(self, _event):
        if not self.study_options_visible:
            self.study_content.pack(fill="x", pady=(10, 0))
            self.study_toggle_icon.config(text="▴")
            self.study_options_visible = True
        else:
            self.study_content.pack_forget()
            self.study_toggle_icon.config(text="▾")
            self.study_options_visible = False

    def show_home(self):
        if self.study_frame:
            self.study_frame.pack_forget()
        self.build_home()

    def open_play(self):
        messagebox.showinfo("Play", "Play mode will be added later.")

    def open_customize(self):
        # Only show this placeholder popup once per session
        if self.customize_info_shown:
            return

        self.customize_info_shown = True
        messagebox.showinfo(
            "Customize",
            "The guitar customization page will be added later.\n\n"
            "For now, you can still change tunings and frets in Study."
        )

    def reset_settings(self):
        self.fret_var.set(12)
        self.show_note_names.set(False)
        self.play_sound.set(False)
        self.interval_direction_var.set("Ascending")

        for i, note in enumerate(DEFAULT_TUNINGS):
            if i < len(self.string_tuning_vars):
                self.string_tuning_vars[i].set(note)
                self.update_frequency_for_string(i)

        self.stop_quiz()
        self.interval_dots = []
        self.explore_points = []
        self.chord_explore_notes = []
        self.draw_points = []
        self.draw_target = None
        self.draw_mode_active = False

        self.update_module_label_and_bottom(initial=True)
        self.update_fretboard()
        self.update_interval_dir_visibility()

    # -------------- Study workspace --------------

    def open_study_module(self, module_name: str):
        if module_name in STUDY_MODULES:
            self.current_module_index = STUDY_MODULES.index(module_name)

        if self.main_frame:
            self.main_frame.pack_forget()

        if self.study_frame is None:
            self.create_study_workspace()

        self.update_module_label_and_bottom(initial=True)
        self.study_frame.pack(expand=True, fill="both")
        self.update_interval_dir_visibility()

    def create_study_workspace(self):
        self.study_frame = tk.Frame(self.root, bg="#f0f0f0")
        self.study_frame.pack(expand=True, fill="both")

        # top bar
        top_frame = tk.Frame(self.study_frame, bg="#f0f0f0")
        top_frame.pack(side="top", fill="x", pady=(5, 0))

        # Home label-button
        home_lbl = tk.Label(
            top_frame,
            text="⟵ Home",
            bg="#e0e0e0",
            fg="#000",
            padx=8,
            pady=3,
            bd=1,
            relief="raised",
            cursor="hand2"
        )
        home_lbl.pack(side="left", padx=(5, 10))
        home_lbl.bind("<Button-1>", lambda _e: self.show_home())
        home_lbl.bind("<Enter>", lambda _e: home_lbl.config(relief="sunken"))
        home_lbl.bind("<Leave>", lambda _e: home_lbl.config(relief="raised"))

        tk.Label(top_frame, text="Frets:", bg="#f0f0f0").pack(side="left")
        self.fret_var.set(12)
        self.fret_spin = tk.Spinbox(
            top_frame,
            from_=12,
            to=24,
            width=4,
            textvariable=self.fret_var,
            command=self.update_fretboard
        )
        self.fret_spin.pack(side="left", padx=(5, 20))

        note_toggle = tk.Checkbutton(
            top_frame,
            text="Display note names",
            variable=self.show_note_names,
            command=self.update_fretboard,
            bg="#f0f0f0"
        )
        note_toggle.pack(side="left", padx=(5, 10))

        # Play sound toggle for fretboard clicks
        sound_toggle = tk.Checkbutton(
            top_frame,
            text="Play sound",
            variable=self.play_sound,
            bg="#f0f0f0"
        )
        sound_toggle.pack(side="left", padx=(0, 20))

        # Big timer display (top-right)
        self.timer_label = tk.Label(
            top_frame,
            text=self.timer_var.get(),
            font=("Helvetica", 20, "bold"),
            bg="#f0f0f0",
            fg="#222"
        )
        self.timer_label.pack(side="right", padx=(0, 20))

        # Reset label acting as button
        self.reset_label = tk.Label(
            top_frame,
            text="Reset",
            bg="#661111",
            fg="white",
            padx=12,
            pady=4,
            bd=2,
            relief="raised",
            font=("Helvetica", 11, "bold"),
            cursor="hand2"
        )
        self.reset_label.pack(side="right", padx=(0, 10))

        self.reset_label.bind("<Button-1>", lambda _e: self.reset_settings())
        self.reset_label.bind("<Enter>", lambda _e: self.reset_label.config(relief="sunken"))
        self.reset_label.bind("<Leave>", lambda _e: self.reset_label.config(relief="raised"))

        # main content container
        content_frame = tk.Frame(self.study_frame, bg="#f0f0f0")
        content_frame.pack(expand=True, fill="both", pady=(10, 0))

        right_frame = tk.Frame(content_frame, bg="#f0f0f0")
        right_frame.pack(side="left", expand=True, fill="both")

        # tabs
        tab_frame = tk.Frame(right_frame, bg="#f0f0f0")
        tab_frame.pack(side="top", anchor="w")

        # Quiz tab as label
        self.quiz_tab_button = tk.Label(
            tab_frame,
            text="Quiz",
            font=("Helvetica", 16, "bold"),
            bd=1,
            relief="sunken",
            padx=10,
            pady=2,
            bg="#ffffff",
            cursor="hand2"
        )
        self.quiz_tab_button.pack(side="left")
        self.quiz_tab_button.bind("<Button-1>", lambda _e: self.switch_to_quiz_mode())

        # Explore tab as label
        self.explore_tab_button = tk.Label(
            tab_frame,
            text="Explore",
            font=("Helvetica", 16, "bold"),
            bd=1,
            relief="raised",
            padx=10,
            pady=2,
            bg="#f0f0f0",
            cursor="hand2"
        )
        self.explore_tab_button.pack(side="left", padx=(5, 0))
        self.explore_tab_button.bind("<Button-1>", lambda _e: self.switch_to_explore_mode())

        # module scroller + score row
        module_row = tk.Frame(right_frame, bg="#f0f0f0")
        module_row.pack(side="top", fill="x", pady=(4, 2))

        prev_lbl = tk.Label(
            module_row,
            text="◀",
            font=("Helvetica", 11),
            bg="#f0f0f0",
            cursor="hand2"
        )
        prev_lbl.pack(side="left")
        prev_lbl.bind("<Button-1>", lambda _e: self.change_module(-1))

        self.module_label = tk.Label(
            module_row,
            text=STUDY_MODULES[self.current_module_index],
            font=("Helvetica", 14, "bold"),
            bg="#f0f0f0"
        )
        self.module_label.pack(side="left", padx=8)

        next_lbl = tk.Label(
            module_row,
            text="▶",
            font=("Helvetica", 11),
            bg="#f0f0f0",
            cursor="hand2"
        )
        next_lbl.pack(side="left")
        next_lbl.bind("<Button-1>", lambda _e: self.change_module(1))

        # score display (right side of module row)
        self.score_label = tk.Label(
            module_row,
            text="Score: 0 / 0",
            font=("Helvetica", 11, "bold"),
            bg="#f0f0f0",
            fg="#333"
        )
        self.score_label.pack(side="right", padx=(0, 10))

        # Quiz settings toggle
        self.quiz_settings_toggle = tk.Label(
            right_frame,
            text="Quiz settings ▾",
            font=("Helvetica", 10),
            bg="#e0e0e0",
            bd=1,
            relief="raised",
            padx=6,
            pady=2,
            cursor="hand2"
        )
        self.quiz_settings_toggle.pack(side="top", anchor="w", padx=(0, 4), pady=(4, 0))
        self.quiz_settings_toggle.bind("<Button-1>", lambda _e: self.toggle_quiz_settings())

        # quiz/middle frame to hold settings + MC/draw UI
        self.middle_frame = tk.Frame(right_frame, bg="#f0f0f0")
        self.middle_frame.pack(side="top", fill="x", pady=(2, 0))

        # quiz settings strip (initially visible) – now uses GRID
        self.quiz_settings_frame = tk.Frame(
            self.middle_frame,
            bg="#f0f0f0",
            highlightbackground="black",
            highlightcolor="black",
            highlightthickness=2,
            bd=0
        )

        # Do NOT pack the frame yet — starts collapsed by default
        self.quiz_settings_visible = False

        # allow columns to stretch so the row can wrap vertically when narrow
        for c in range(0, 12):
            self.quiz_settings_frame.grid_columnconfigure(c, weight=1)

        # --- quiz settings controls (GRID LAYOUT) ---
        row = 0
        col = 0

        # Quiz type
        tk.Label(self.quiz_settings_frame, text="Quiz type:", bg="#f0f0f0").grid(
            row=row, column=col, sticky="w", padx=4, pady=2
        )
        col += 1
        self.quiz_type_spin = tk.Spinbox(
            self.quiz_settings_frame,
            values=("Multiple Choice", "Draw"),
            textvariable=self.quiz_type_var,
            width=16,
            state="readonly",
            wrap=True
        )
        self.quiz_type_spin.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Range (frets)
        tk.Label(self.quiz_settings_frame, text="Range (frets):", bg="#f0f0f0").grid(
            row=row, column=col, sticky="w", padx=4, pady=2
        )
        col += 1
        self.range_spin = tk.Spinbox(
            self.quiz_settings_frame,
            from_=1,
            to=24,
            width=4,
            textvariable=self.range_frets_var
        )
        self.range_spin.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Direction (Intervals only – visibility handled below)
        self.interval_dir_label = tk.Label(
            self.quiz_settings_frame, text="Direction:", bg="#f0f0f0"
        )
        self.interval_dir_label.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1
        self.interval_dir_spin = tk.Spinbox(
            self.quiz_settings_frame,
            values=("Ascending", "Descending"),
            textvariable=self.interval_direction_var,
            width=10,
            state="readonly",
            wrap=True
        )
        self.interval_dir_spin.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Timer (s)
        tk.Label(self.quiz_settings_frame, text="Timer (s):", bg="#f0f0f0").grid(
            row=row, column=col, sticky="w", padx=4, pady=2
        )
        col += 1
        self.timer_spin = tk.Spinbox(
            self.quiz_settings_frame,
            from_=0.5,
            to=20.0,
            increment=0.5,
            format="%.1f",
            width=5,
            textvariable=self.timer_var
        )
        self.timer_spin.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Reset delay (s)
        tk.Label(self.quiz_settings_frame, text="Reset delay (s):", bg="#f0f0f0").grid(
            row=row, column=col, sticky="w", padx=4, pady=2
        )
        col += 1
        self.reset_delay_spin = tk.Spinbox(
            self.quiz_settings_frame,
            from_=0.5,
            to=10.0,
            increment=0.5,
            format="%.1f",
            width=5,
            textvariable=self.reset_delay_var
        )
        self.reset_delay_spin.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Sfx checkbox
        self.sfx_check = tk.Checkbutton(
            self.quiz_settings_frame,
            text="Sfx",
            bg="#f0f0f0",
            variable=self.sfx_enabled
        )
        self.sfx_check.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Questions count
        tk.Label(self.quiz_settings_frame, text="Questions:", bg="#f0f0f0").grid(
            row=row, column=col, sticky="w", padx=4, pady=2
        )
        col += 1
        self.questions_spin = tk.Spinbox(
            self.quiz_settings_frame,
            from_=1,
            to=100,
            width=5,
            textvariable=self.num_questions_var
        )
        self.questions_spin.grid(row=row, column=col, sticky="w", padx=4, pady=2)
        col += 1

        # Begin label-button at the end of the row
        self.begin_label = tk.Label(
            self.quiz_settings_frame,
            text="Begin",
            bg="#2e8b57",
            fg="white",
            padx=12,
            pady=4,
            bd=2,
            relief="raised",
            font=("Helvetica", 11, "bold"),
            cursor="hand2"
        )
        self.begin_label.grid(row=row, column=col, sticky="e", padx=6, pady=2)

        self.begin_label.bind("<Button-1>", lambda _e: self.toggle_quiz())
        self.begin_label.bind("<Enter>", lambda _e: self.begin_label.config(relief="sunken"))
        self.begin_label.bind("<Leave>", lambda _e: self.begin_label.config(relief="raised"))

        # area for MC options / draw instructions + feedback
        self.quiz_content_frame = tk.Frame(self.middle_frame, bg="#f0f0f0")
        self.quiz_content_frame.pack(side="top", fill="x", padx=4, pady=(0, 4))

        # neck canvas
        self.neck_canvas = tk.Canvas(
            right_frame,
            bg="#f8eed8",
            highlightthickness=0
        )
        self.neck_canvas.pack(side="top", expand=True, fill="both", pady=(5, 0))
        self.neck_canvas.bind("<Configure>", self.on_canvas_resize)
        self.neck_canvas.bind("<Button-1>", self.on_canvas_click)

        # tuner widgets
        self.string_tuning_vars = []
        self.string_freq_labels = []
        self.tuner_windows = []
        self.string_enabled_vars = []

        for i, note in enumerate(DEFAULT_TUNINGS):
            var = tk.StringVar(value=note)
            frame = tk.Frame(self.neck_canvas, bg="#d9b384", highlightthickness=0)

            # NEW: per-string enable/disable toggle
            enabled_var = tk.BooleanVar(value=True)
            toggle_btn = tk.Checkbutton(
                frame,
                variable=enabled_var,
                command=lambda idx=i: self.on_string_enable_changed(idx),
                bg="#d9b384",
                bd=0,
                highlightthickness=0
            )
            toggle_btn.pack(side="left", padx=(0, 2))

            combo = ttk.Combobox(
                frame, values=NOTES, textvariable=var,
                state="readonly", width=4
            )
            combo.pack(side="left")
            combo.bind("<<ComboboxSelected>>",
                       lambda _e, idx=i: self.on_tuning_changed(idx))

            freq_label = tk.Label(
                frame, text="", font=("Helvetica", 8),
                fg="#222", bg="#d9b384"
            )
            freq_label.pack(side="left", padx=(4, 0))

            win_id = self.neck_canvas.create_window(0, 0, window=frame, anchor="w")

            self.string_tuning_vars.append(var)
            self.string_freq_labels.append(freq_label)
            self.tuner_windows.append(win_id)
            self.string_enabled_vars.append(enabled_var)
        # bottom frame
        self.bottom_frame = tk.Frame(self.study_frame, bg="#f0f0f0")
        self.bottom_frame.pack(side="bottom", fill="x", pady=(4, 4))

        self.update_all_frequencies()
        self.build_fretboard()
        self._style_quiz_tab()
        self.update_module_label_and_bottom(initial=True)
        self.update_interval_dir_visibility()

    # -------- module navigation / bottom text --------

    def change_module(self, direction: int):
        self.stop_quiz()
        self.current_module_index = (self.current_module_index + direction) % len(STUDY_MODULES)
        self.update_module_label_and_bottom()
        self.update_interval_dir_visibility()

    def clear_bottom_frame(self):
        if not self.bottom_frame:
            return
        for child in self.bottom_frame.winfo_children():
            child.destroy()
        self.result_label = None

    def update_module_label_and_bottom(self, initial=False):
        if self.module_label:
            self.module_label.config(text=STUDY_MODULES[self.current_module_index])

        if not self.bottom_frame:
            return

        self.clear_bottom_frame()

        module = STUDY_MODULES[self.current_module_index]
        if module == "Intervals":
            txt = "Intervals: Quiz for interval ID, Explore to click two notes and see the interval."
        elif module == "Chords":
            txt = "Chords: Quiz for naming, Explore to build voicings and see chord names."
        elif module == "Arpeggios":
            txt = "Arpeggios quiz: press Begin to generate questions."
        else:
            txt = f"{module} module will be expanded later. Fretboard is still interactive."

        self.result_label = tk.Label(
            self.bottom_frame,
            text=txt,
            font=("Helvetica", 10, "italic"),
            bg="#f0f0f0"
        )
        self.result_label.pack(side="left", padx=10)

    # -------- tuning / frequencies --------

    def get_open_midi_for_string(self, string_index: int) -> int:
        default_note = DEFAULT_TUNINGS[string_index]
        note_name = self.string_tuning_vars[string_index].get()
        default_idx = NOTE_TO_INDEX[default_note]
        new_idx = NOTE_TO_INDEX[note_name]
        semitone_diff = new_idx - default_idx
        return BASE_MIDI[string_index] + semitone_diff

    def on_tuning_changed(self, string_index: int):
        self.update_frequency_for_string(string_index)
        if self.show_note_names.get():
            self.update_fretboard()

    def update_all_frequencies(self):
        for i in range(len(DEFAULT_TUNINGS)):
            self.update_frequency_for_string(i)

    def update_frequency_for_string(self, string_index: int):
        midi_val = self.get_open_midi_for_string(string_index)
        freq = midi_to_freq(midi_val)
        self.string_freq_labels[string_index].config(text=f"{freq:.2f} Hz")

    def on_string_enable_changed(self, string_index: int):
        """
        Called when a string enable/disable toggle is clicked.
        If we're in Chords / Explore / Name mode, re-apply the chord
        so it respects the enabled-string mask.
        """
        module = STUDY_MODULES[self.current_module_index]
        if (
            module == "Chords"
            and self.mode == "explore"
            and hasattr(self, "explore_mode_type")
            and self.explore_mode_type.get() == "Name"
        ):
            self.try_apply_explore_chord()

    # -------- intervals / chords helpers --------

    def get_note_midi_visual(self, string_num: int, fret: int) -> int:
        idx = string_num - 1
        return self.get_open_midi_for_string(idx) + fret

    def compute_interval_name(self, s1, f1, s2, f2) -> str:
        """
        Naming rules:

        - diff < 12  → simple intervals from INTERVAL_NAMES
        - diff == 12 → octave
        - diff == 19 → Perfect 12th (octave + perfect 5th)
        - diff == 24 → double octave
        - 13–23     → named explicitly:
              13: minor 9th
              14: major 9th
              15: minor 10th
              16: major 10th
              17: perfect 11th
              18: flat 12th
              19: Perfect 12th (handled above)
              20: flat 13th
              21: 13th
              22: min 14th
              23: major 14th
        - diff > 24 → generic compound name (N-th)
        """

        m1 = self.get_note_midi_visual(s1, f1)
        m2 = self.get_note_midi_visual(s2, f2)
        diff = abs(m2 - m1)

        if diff == 0:
            return "unison"

        # special intervals
        if diff == 12:
            return "octave"

        if diff == 19:
            return "Perfect 12th"

        if diff == 24:
            return "double octave"

        # explicit naming for 13–23 semitones
        if 13 <= diff <= 23:
            explicit = {
                13: "minor 9th",
                14: "major 9th",
                15: "minor 10th",
                16: "major 10th",
                17: "perfect 11th",
                18: "flat 12th",
                # 19 handled above
                20: "flat 13th",
                21: "13th",
                22: "min 14th",
                23: "major 14th",
            }
            if diff in explicit:
                return explicit[diff]

        # simple interval (<12)
        if diff < 12:
            sem = diff % 12
            return INTERVAL_NAMES.get(sem, f"{sem} semitones")

        # generic compound N-th for >24
        octave_count = diff // 12
        simple = diff % 12

        semitone_to_number = {
            0: 1,   # unison
            1: 2,
            2: 2,
            3: 3,
            4: 3,
            5: 4,
            6: 4,
            7: 5,
            8: 6,
            9: 6,
            10: 7,
            11: 7,
        }

        simple_number = semitone_to_number.get(simple, 1)
        comp_number = simple_number + 7 * octave_count

        return f"{comp_number}th"

    # -------- audio: play notes & sfx --------

    def play_note_midi(self, midi_number: int, duration: float = 0.4):
        if not self.play_sound.get():
            return
        ok = audio_play_note_midi(midi_number, duration)
        if not ok and not self.warned_no_audio:
            messagebox.showwarning(
                "Audio not available",
                "To enable sound, install 'simpleaudio' and 'numpy':\n\n"
                "    pip install simpleaudio numpy"
            )
            self.warned_no_audio = True

    def play_tick(self):
        if not self.sfx_enabled.get():
            return
        ok = audio_play_note_midi(84, 0.18)
        if not ok and not self.warned_no_audio:
            messagebox.showwarning(
                "Audio not available",
                "Sound is not available. Check that audio dependencies "
                "(e.g. numpy + simpleaudio or a system player) are installed."
            )
            self.warned_no_audio = True

    def play_times_up_sound(self):
        if not self.sfx_enabled.get():
            return
        ok = audio_play_note_midi(40, 0.35)
        if not ok and not self.warned_no_audio:
            messagebox.showwarning(
                "Audio not available",
                "Sound is not available. Check that audio dependencies "
                "(e.g. numpy + simpleaudio or a system player) are installed."
            )
            self.warned_no_audio = True

    def play_correct_chime(self):
        if not self.sfx_enabled.get():
            return
        ok = audio_play_note_midi(88, 0.18)
        if ok:
            audio_play_note_midi(95, 0.20)
        if not ok and not self.warned_no_audio:
            messagebox.showwarning(
                "Audio not available",
                "Sound is not available. Check that audio dependencies "
                "(e.g. numpy + simpleaudio or a system player) are installed."
            )
            self.warned_no_audio = True

    def play_interval_question_audio(self, midi1: int, midi2: int):
        """
        Automatically play the two notes for an interval question, 1 second apart,
        using the Intervals direction setting (Ascending / Descending).
        Uses the Sfx toggle (NOT the 'Play sound' fretboard toggle).
        """
        if not self.sfx_enabled.get():
            return

        # decide which note is first based on direction
        low = min(midi1, midi2)
        high = max(midi1, midi2)
        direction = self.interval_direction_var.get()

        if direction == "Descending":
            first, second = high, low
        else:  # Ascending / default
            first, second = low, high

        ok = audio_play_note_midi(first, 0.4)
        if not ok and not self.warned_no_audio:
            messagebox.showwarning(
                "Audio not available",
                "Sound is not available. Check that audio dependencies "
                "(e.g. numpy + simpleaudio or a system player) are installed."
            )
            self.warned_no_audio = True
            return

        self.root.after(1000, lambda: audio_play_note_midi(second, 0.4))

    # -------- tab styling --------

    def _style_quiz_tab(self):
        if self.quiz_tab_button and self.explore_tab_button:
            self.quiz_tab_button.config(bg="#ffffff", relief="sunken")
            self.explore_tab_button.config(bg="#f0f0f0", relief="raised")
        if self.neck_canvas:
            self.neck_canvas.config(bg="#f8eed8")

    def _style_explore_tab(self):
        if self.quiz_tab_button and self.explore_tab_button:
            self.quiz_tab_button.config(bg="#f0f0f0", relief="raised")
            self.explore_tab_button.config(bg="#ffffff", relief="sunken")
        if self.neck_canvas:
            self.neck_canvas.config(bg="#d9c8ff")

    # -------- Quiz settings visibility / toggle --------

    def toggle_quiz_settings(self):
        if not self.quiz_settings_frame:
            return
        if self.quiz_settings_visible:
            self.quiz_settings_frame.pack_forget()
            self.quiz_settings_toggle.config(text="Quiz settings ▾")
            self.quiz_settings_visible = False

            
        else:
            self.quiz_settings_frame.pack(side="top", anchor="nw", padx=4, pady=(4, 4))
            self.quiz_settings_toggle.config(text="Quiz settings ▴")
            self.quiz_settings_visible = True
        self.update_interval_dir_visibility()

    def toggle_explore_settings(self):
        if not self.explore_settings_visible:
            self.build_explore_settings()
            self.explore_settings_visible = True
            self.explore_settings_toggle.config(text="Explore settings ▴")
        else:
            if self.explore_settings_frame:
                self.explore_settings_frame.pack_forget()
            self.explore_settings_visible = False
            self.explore_settings_toggle.config(text="Explore settings ▾")

    def build_explore_settings(self):
        if self.explore_settings_frame:
            self.explore_settings_frame.pack_forget()

        self.explore_settings_frame = tk.Frame(
            self.middle_frame,
            bg="#f0f0f0",
            highlightbackground="black",
            highlightthickness=2
        )
        self.explore_settings_frame.pack(side="top", anchor="nw", padx=4, pady=4, fill="x")

        # Mode selector
        mode_row = tk.Frame(self.explore_settings_frame, bg="#f0f0f0")
        mode_row.pack(anchor="w", pady=(2,6))

        tk.Label(mode_row, text="Mode:", bg="#f0f0f0").pack(side="left", padx=4)

        mode_spin = tk.Spinbox(
            mode_row,
            values=("Name", "Draw"),
            textvariable=self.explore_mode_type,
            width=8,
            state="readonly",
            command=self.update_explore_mode_view
        )
        mode_spin.pack(side="left", padx=4)

        # Range (frets) – share same IntVar as quiz settings
        range_row = tk.Frame(self.explore_settings_frame, bg="#f0f0f0")
        range_row.pack(anchor="w", pady=(0, 6))

        tk.Label(range_row, text="Range (frets):", bg="#f0f0f0").pack(side="left", padx=4)

        self.explore_range_spin = tk.Spinbox(
            range_row,
            from_=1,
            to=24,
            width=4,
            textvariable=self.range_frets_var
        )
        self.explore_range_spin.pack(side="left", padx=4)

        # Container for name mode UI
        self.name_mode_frame = tk.Frame(self.explore_settings_frame, bg="#f0f0f0")
        self.draw_mode_frame = tk.Frame(self.explore_settings_frame, bg="#f0f0f0")

        self.update_explore_mode_view()

    def update_explore_mode_view(self):
        # Clear both
        self.name_mode_frame.pack_forget()
        self.draw_mode_frame.pack_forget()

        mode = self.explore_mode_type.get()

        if mode == "Draw":
            self.draw_mode_frame.pack(anchor="nw", fill="x")
            return

        # Otherwise Name Mode:
        self.name_mode_frame.pack(anchor="nw", fill="x")

        # ---------- Shape row (CAGED) ----------
        shape_row = tk.Frame(self.name_mode_frame, bg="#f0f0f0")
        shape_row.pack(anchor="w", pady=(0, 4))

        tk.Label(shape_row, text="Shape:", bg="#f0f0f0").pack(side="left", padx=4)

        shape_spin = tk.Spinbox(
            shape_row,
            values=("C shape", "A shape", "G shape", "E shape", "D shape"),
            textvariable=self.explore_shape_var,
            width=8,
            state="readonly",
            command=self.try_apply_explore_chord,  # re-apply voicing when shape changes
        )
        shape_spin.pack(side="left", padx=4)

        # ---------- Roots row ----------
        roots = ["A", "A#", "B", "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#"]

        root_row = tk.Frame(self.name_mode_frame, bg="#f0f0f0")
        root_row.pack(anchor="w", pady=(0,4))

        tk.Label(root_row, text="Root:", bg="#f0f0f0").pack(side="left", padx=4)

        for r in roots:
            lbl = tk.Label(
                root_row,
                text=r,
                font=("Helvetica", 10),
                bg="#e6e6e6",
                bd=1,
                relief="raised",
                padx=6,
                pady=2,
                cursor="hand2"
            )
            lbl.pack(side="left", padx=3)
            lbl.bind("<Button-1>", lambda _e, root=r: self.select_chord_root(root))

        # ---------- Qualities row ----------
        qualities = ["maj", "min", "dom", "dim", "aug", "sus2", "sus4"]

        qual_row = tk.Frame(self.name_mode_frame, bg="#f0f0f0")
        qual_row.pack(anchor="w", pady=(0,4))

        tk.Label(qual_row, text="Quality:", bg="#f0f0f0").pack(side="left", padx=4)

        for q in qualities:
            lbl = tk.Label(
                qual_row,
                text=q,
                font=("Helvetica", 10),
                bg="#e6e6e6",
                bd=1,
                relief="raised",
                padx=6,
                pady=2,
                cursor="hand2"
            )
            lbl.pack(side="left", padx=3)
            lbl.bind("<Button-1>", lambda _e, qual=q: self.select_chord_quality(qual))

    def select_chord_root(self, root):
        self.explore_selected_root.set(root)
        self.try_apply_explore_chord()

    def select_chord_quality(self, qual):
        self.explore_selected_quality.set(qual)
        self.try_apply_explore_chord()

    def try_apply_explore_chord(self):
        root = self.explore_selected_root.get()
        qual = self.explore_selected_quality.get()
        if not root or not qual:
            return

        full_name = root + " " + qual

        # Update bottom text
        self.show_chord_explore_message(f"Explore: {full_name}")

        # Ask theory.py for the chord’s pitch classes
        try:
            notes = chord_notes_from_name(full_name)
        except KeyError:
            # theory table doesn’t know this chord name
            return

        # Clear previous explore dots
        self.interval_dots = []
        self.chord_explore_notes = []

        # Respect enabled strings if that helper exists
        if hasattr(self, "get_enabled_strings"):
            enabled_strings = self.get_enabled_strings()
        else:
            enabled_strings = list(range(1, 7))

        # For now: show ALL matching notes on the enabled strings
        self.interval_dots = [
            (s, f)
            for s in enabled_strings
            for f in range(0, self.fret_count + 1)
            if (self.get_note_midi_visual(s, f) % 12) in notes
        ]

        self.update_fretboard()
        
    def _find_chord_voicing(self, cands_per_string, max_span, root_pc, preferred_root_string=None):
        """
        Pick one playable voicing:
        - At most one note per string
        - Fret span (max - min) <= max_span
        - Must contain at least one root note
        - Prefer voicings with more strings, then a root on the preferred_root_string,
          then lower average fret.
        """
        strings = sorted(cands_per_string.keys())

        best = None
        best_score = None

        def backtrack(i, current):
            nonlocal best, best_score

            if i == len(strings):
                if not current:
                    return
                frets = [f for (_s, f) in current]
                span = max(frets) - min(frets)
                if span > max_span:
                    return

                # Require at least one root note in the voicing
                has_root = False
                has_pref_root = False
                for s, f in current:
                    pc = self.get_note_midi_visual(s, f) % 12
                    if pc == root_pc:
                        has_root = True
                        if preferred_root_string is not None and s == preferred_root_string:
                            has_pref_root = True
                if not has_root:
                    return

                num_strings = len(current)
                avg_fret = sum(frets) / len(frets)

                # Higher score is better
                score = (num_strings, int(has_pref_root), -avg_fret)

                if best_score is None or score > best_score:
                    best_score = score
                    best = list(current)
                return

            s = strings[i]

            # Option 1: mute this string
            backtrack(i + 1, current)

            # Option 2: try each candidate fret on this string
            for f in cands_per_string[s]:
                current.append((s, f))
                frets = [ff for (_ss, ff) in current]
                if len(frets) > 1:
                    span = max(frets) - min(frets)
                    if span > max_span:
                        current.pop()
                        continue
                backtrack(i + 1, current)
                current.pop()

        backtrack(0, [])
        return best

    def update_interval_dir_visibility(self):
        """
        Show/hide the Direction controls for Intervals quiz.
        These widgets live in a GRID, so we use grid()/grid_remove().
        """
        if not (self.interval_dir_label and self.interval_dir_spin):
            return

        is_intervals = STUDY_MODULES[self.current_module_index] == "Intervals"
        is_quiz_mode = (self.mode == "quiz")

        if is_intervals and is_quiz_mode:
            # restore previous grid positions
            self.interval_dir_label.grid()
            self.interval_dir_spin.grid()
        else:
            self.interval_dir_label.grid_remove()
            self.interval_dir_spin.grid_remove()

    # -------- modes / Begin-Stop --------

    def switch_to_quiz_mode(self):
        # Show quiz settings button
        if self.quiz_settings_toggle:
            self.quiz_settings_toggle.pack(side="top", anchor="w", padx=(0, 4), pady=(4, 0))

        # Hide explore settings UI if present
        if hasattr(self, "explore_settings_toggle"):
            self.explore_settings_toggle.pack_forget()
        if self.explore_settings_frame:
            self.explore_settings_frame.pack_forget()
            self.explore_settings_visible = False
        self.mode = "quiz"
        self._style_quiz_tab()
        self.update_interval_dir_visibility()
        self.update_fretboard()

    def switch_to_explore_mode(self):
        self.stop_quiz()
        self.mode = "explore"
        self._style_explore_tab()
        if self.quiz_settings_visible and self.quiz_settings_frame:
            self.quiz_settings_frame.pack_forget()
            self.quiz_settings_toggle.config(text="Quiz settings ▾")
            self.quiz_settings_visible = False
        self.enter_explore_mode()
        self.update_interval_dir_visibility()
        # Hide quiz settings button
        self.quiz_settings_toggle.pack_forget()

        # Show explore settings button
        if not hasattr(self, "explore_settings_toggle"):
            self.explore_settings_toggle = tk.Label(
                self.middle_frame,
                text="Explore settings ▾",
                font=("Helvetica", 10),
                bg="#e0e0e0",
                bd=1,
                relief="raised",
                padx=6,
                pady=2,
                cursor="hand2"
            )
            self.explore_settings_toggle.bind("<Button-1>", lambda _e: self.toggle_explore_settings())

        self.explore_settings_toggle.pack(side="top", anchor="w", padx=(0, 4), pady=(4, 0))

        self.enter_explore_mode()
        self.update_interval_dir_visibility()

    def toggle_quiz(self):
        if not self.quiz_running:
            self.start_quiz()
        else:
            self.stop_quiz()

    def start_quiz(self):
        self.quiz_running = True
        self.flashcard_running = False
        self.mode = "quiz"
        self._style_quiz_tab()
        self.update_interval_dir_visibility()

        # reset draw & dots
        self.draw_mode_active = False
        self.draw_target = None
        self.draw_points = []
        self.interval_dots = []
        self.update_fretboard()

        # reset score + question counters
        self.score_correct = 0
        self.score_total = 0
        self.update_score_label()

        if self.begin_label:
            self.begin_label.config(text="Stop", bg="#aa3333")

        module = STUDY_MODULES[self.current_module_index]
        qtype = self.quiz_type_var.get()

        if module in ("Intervals", "Chords", "Arpeggios"):
            if qtype == "Draw":
                self.start_draw_round()
            else:
                self.start_multiple_choice_round()
        else:
            self.clear_bottom_frame()
            self.result_label = tk.Label(
                self.bottom_frame,
                text=f"{module} quiz coming soon.",
                font=("Helvetica", 10, "italic"),
                bg="#f0f0f0"
            )
            self.result_label.pack(side="left", padx=10)

    # -------- MC engine + timer --------

    def _start_timer(self):
        try:
            total = float(self.timer_var.get())
        except ValueError:
            total = 10.0
        self.mc_time_left = total
        self.tick_step_index = None

        if self.timer_label:
            self.timer_label.config(text=f"{self.mc_time_left:4.1f}")

        if self.mc_countdown_id is not None:
            self.root.after_cancel(self.mc_countdown_id)
            self.mc_countdown_id = None

        self.mc_countdown_id = self.root.after(100, self._update_countdown)

    def ensure_quiz_feedback_label(self):
        """Create (or return existing) feedback label in the quiz area."""
        if self.quiz_feedback_label is None or not self.quiz_feedback_label.winfo_exists():
            self.quiz_feedback_label = tk.Label(
                self.quiz_content_frame,
                font=("Helvetica", 11),
                bg="#f0f0f0",
                fg="black"
            )
            self.quiz_feedback_label.pack(side="top", anchor="w", padx=4, pady=(2, 0))
        return self.quiz_feedback_label

    def _update_countdown(self):
        if not self.quiz_running:
            self.mc_countdown_id = None
            return

        self.mc_time_left -= 0.1
        if self.mc_time_left <= 0:
            self.mc_time_left = 0.0
            if self.timer_label:
                self.timer_label.config(text=f"{self.mc_time_left:4.1f}")

            # ker-plunk at timer end
            self.play_times_up_sound()

            # timeout = attempted but not correct
            self.score_total += 1
            self.update_score_label()

            if self.current_correct_answer:
                lbl = self.ensure_quiz_feedback_label()
                msg = f"Time's up! The correct answer is: {self.current_correct_answer}."
                lbl.config(text=msg, fg="black")

            if self.mc_countdown_id is not None:
                self.root.after_cancel(self.mc_countdown_id)
                self.mc_countdown_id = None

            self._schedule_next_question()
            return

        if self.timer_label:
            self.timer_label.config(text=f"{self.mc_time_left:4.1f}")

        # Ticking in last 3 seconds, every ~0.5 s
        if 0 < self.mc_time_left <= 3:
            idx = int(self.mc_time_left * 2)  # 0.5s steps
            if self.tick_step_index is None or idx != self.tick_step_index:
                self.tick_step_index = idx
                self.play_tick()

        self.mc_countdown_id = self.root.after(100, self._update_countdown)

    def _schedule_next_question(self):
        if not self.quiz_running:
            return
        try:
            delay_s = float(self.reset_delay_var.get())
        except ValueError:
            delay_s = 1.5
        delay_ms = max(0, int(delay_s * 1000))

        try:
            max_q = int(self.num_questions_var.get())
        except ValueError:
            max_q = 10

        if self.score_total >= max_q:
            self.stop_quiz()
            return

        self.root.after(delay_ms, self._start_next_round)

    def _start_next_round(self):
        if not self.quiz_running:
            return
        module = STUDY_MODULES[self.current_module_index]
        qtype = self.quiz_type_var.get()

        if qtype == "Draw":
            self.start_draw_round()
        else:
            if module in ("Intervals", "Chords", "Arpeggios"):
                self.start_multiple_choice_round()
            else:
                self.start_multiple_choice_round()

    def clear_quiz_content(self):
        for child in self.quiz_content_frame.winfo_children():
            child.destroy()
        self.mc_labels = []
        self.quiz_feedback_label = None

    def update_score_label(self):
        if self.score_label is not None:
            self.score_label.config(text=f"Score: {self.score_correct} / {self.score_total}")

    def start_multiple_choice_round(self):
        if not self.quiz_running:
            return

        self.clear_quiz_content()

        module = STUDY_MODULES[self.current_module_index]

        max_fret = max(1, min(self.range_frets_var.get(), self.fret_count))

        s1 = random.randint(1, 6)
        f1 = random.randint(0, max_fret)
        s2 = random.randint(1, 6)
        f2 = random.randint(0, max_fret)

        # enforce ascending / descending visual order for Intervals
        if module == "Intervals":
            m1 = self.get_note_midi_visual(s1, f1)
            m2 = self.get_note_midi_visual(s2, f2)
            direction = self.interval_direction_var.get()
            if direction == "Ascending":
                if m2 < m1:
                    s1, s2 = s2, s1
                    f1, f2 = f2, f1
            elif direction == "Descending":
                if m2 > m1:
                    s1, s2 = s2, s1
                    f1, f2 = f2, f1

        # compute correct answer
        correct_name = self.compute_interval_name(s1, f1, s2, f2)
        self.current_correct_answer = correct_name

        # show notes on fretboard
        self.interval_dots = [(s1, f1), (s2, f2)]
        self.update_fretboard()

        # auto-play pair for Intervals MC, using Sfx + direction
        if module == "Intervals":
            midi1 = self.get_note_midi_visual(s1, f1)
            midi2 = self.get_note_midi_visual(s2, f2)
            self.play_interval_question_audio(midi1, midi2)

        # build answer choices
        all_names = list(set(INTERVAL_NAMES.values()))
        choices = {correct_name}
        while len(choices) < 4 and len(choices) < len(all_names):
            choices.add(random.choice(all_names))
        choice_list = list(choices)
        random.shuffle(choice_list)

        question = (
            f"Quiz: What is the interval between (S{s1}, F{f1}) "
            f"and (S{s2}, F{f2})?"
        )
        q_lbl = tk.Label(
            self.quiz_content_frame,
            text=question,
            font=("Helvetica", 11),
            bg="#f0f0f0"
        )
        q_lbl.pack(side="top", anchor="w", padx=4, pady=(0, 4))

        btn_frame = tk.Frame(self.quiz_content_frame, bg="#f0f0f0")
        btn_frame.pack(side="top", anchor="w", padx=4, pady=(0, 4))

        for name in choice_list:
            lbl = tk.Label(
                btn_frame,
                text=name,
                font=("Helvetica", 10),
                padx=8,
                pady=3,
                bd=1,
                relief="raised",
                bg="#f2f2f2",
                cursor="hand2"
            )
            lbl.pack(side="left", padx=4)
            lbl.bind("<Button-1>", lambda _e, n=name: self.check_mc_answer(n))
            lbl.bind("<Enter>", lambda e, l=lbl: l.config(relief="sunken"))
            lbl.bind("<Leave>", lambda e, l=lbl: l.config(relief="raised"))
            self.mc_labels.append(lbl)

        self._start_timer()

    def check_mc_answer(self, chosen_name: str):
        if self.mc_countdown_id is not None:
            self.root.after_cancel(self.mc_countdown_id)
            self.mc_countdown_id = None

        correct = self.current_correct_answer

        if chosen_name == correct:
            msg = f"Correct! It’s a {correct}."
            self.play_correct_chime()
        else:
            msg = f"Not quite. The correct answer is: {correct}."
            self.play_times_up_sound()

        self.score_total += 1
        if chosen_name == correct:
            self.score_correct += 1
        self.update_score_label()

        lbl = self.ensure_quiz_feedback_label()
        lbl.config(text=msg, fg="black")

        if self.quiz_running:
            self._schedule_next_question()

    # -------- Draw-mode quiz engine --------

    def start_draw_round(self):
        if not self.quiz_running:
            return

        self.draw_mode_active = True
        self.draw_points = []
        self.interval_dots = []
        self.update_fretboard()
        self.clear_quiz_content()

        module = STUDY_MODULES[self.current_module_index]

        if module == "Intervals":
            self.start_interval_draw_round()
        elif module == "Chords":
            self.start_chord_draw_round()
        elif module == "Arpeggios":
            self.start_arpeggio_draw_round()
        else:
            info = tk.Label(
                self.quiz_content_frame,
                text=f"{module} Draw-mode is not implemented yet.",
                font=("Helvetica", 11),
                bg="#f0f0f0"
            )
            info.pack(side="left", padx=4)
            self.draw_mode_active = False
            return

        self._start_timer()

    def start_interval_draw_round(self):
        semitone = random.choice(list(INTERVAL_NAMES.keys()))
        name = INTERVAL_NAMES[semitone]

        self.draw_target = {"type": "interval", "semitones": semitone, "name": name}

        question = f"Draw mode: place any two notes that form a {name}."
        lbl = tk.Label(
            self.quiz_content_frame,
            text=question,
            font=("Helvetica", 11),
            bg="#f0f0f0"
        )
        lbl.pack(side="left", padx=4)

    def start_chord_draw_round(self):
        chord_name = random.choice(ALL_CHORD_NAMES)
        self.draw_target = {"type": "chord", "name": chord_name}

        question = f"Draw mode: place notes to form any voicing of {chord_name}."
        lbl = tk.Label(
            self.quiz_content_frame,
            text=question,
            font=("Helvetica", 11),
            bg="#f0f0f0"
        )
        lbl.pack(side="left", padx=4)

    def start_arpeggio_draw_round(self):
        arp_name = random.choice(ALL_ARPEGGIO_NAMES)
        chord_name = arpeggio_to_chord_name(arp_name)

        self.draw_target = {
            "type": "arpeggio",
            "name": arp_name,
            "chord_name": chord_name,
        }

        question = f"Draw mode: place notes that match the arpeggio {arp_name} ({chord_name})."
        lbl = tk.Label(
            self.quiz_content_frame,
            text=question,
            font=("Helvetica", 11),
            bg="#f0f0f0"
        )
        lbl.pack(side="left", padx=4)

    def handle_interval_draw_click(self, string_num, fret):
        if (not self.draw_mode_active or
                not self.draw_target or
                self.draw_target.get("type") != "interval"):
            return

        if len(self.draw_points) >= 2:
            self.draw_points = []

        self.draw_points.append((string_num, fret))
        self.interval_dots = list(self.draw_points)
        self.update_fretboard()

        if len(self.draw_points) == 2:
            (s1, f1), (s2, f2) = self.draw_points
            drawn_name = self.compute_interval_name(s1, f1, s2, f2)
            target_name = self.draw_target["name"]

            if drawn_name == target_name:
                msg = f"Correct! You drew a {target_name}."
                self.play_correct_chime()
            else:
                msg = f"You drew a {drawn_name}. Target was {target_name}."
                self.play_times_up_sound()

            if self.result_label is None:
                self.result_label = tk.Label(self.bottom_frame, font=("Helvetica", 11), bg="#f0f0f0")
                self.result_label.pack(side="left", padx=10)
            self.result_label.config(text=msg)

            self._schedule_next_question()

    def handle_chord_draw_click(self, string_num, fret):
        if (not self.draw_mode_active or
                not self.draw_target or
                self.draw_target.get("type") != "chord"):
            return

        existing = None
        for p in self.draw_points:
            if p[0] == string_num and p[1] == fret:
                existing = p
                break
        if existing:
            self.draw_points.remove(existing)
        else:
            self.draw_points.append((string_num, fret))

        self.interval_dots = list(self.draw_points)
        self.update_fretboard()

        if not self.draw_points:
            if self.result_label:
                self.result_label.config(
                    text=f"Draw mode: place notes to form any voicing of {self.draw_target['name']}."
                )
            return

        pcs = sorted({self.get_note_midi_visual(s, f) % 12 for (s, f) in self.draw_points})
        best_name, _alts = detect_chord_from_pitch_classes(pcs)

        target_name = self.draw_target["name"]

        if self.result_label is None:
            self.result_label = tk.Label(self.bottom_frame, font=("Helvetica", 11), bg="#f0f0f0")
            self.result_label.pack(side="left", padx=10)

        if best_name == target_name:
            self.result_label.config(text=f"Correct! You drew {target_name}.")
            self.play_correct_chime()
            self._schedule_next_question()
        else:
            shown = best_name if best_name is not None else "no clear chord yet"
            self.result_label.config(
                text=f"Target: {target_name}. Currently detected: {shown}."
            )

    def handle_arpeggio_draw_click(self, string_num, fret):
        if (not self.draw_mode_active or
                not self.draw_target or
                self.draw_target.get("type") != "arpeggio"):
            return

        chord_name = self.draw_target.get("chord_name")
        if not chord_name:
            return

        original_type = self.draw_target["type"]
        original_name = self.draw_target["name"]
        self.draw_target["type"] = "chord"
        self.draw_target["name"] = chord_name

        self.handle_chord_draw_click(string_num, fret)

        self.draw_target["type"] = original_type
        self.draw_target["name"] = original_name

    def stop_quiz(self):
        self.quiz_running = False
        self.flashcard_running = False

        if self.mc_timer_id is not None:
            self.root.after_cancel(self.mc_timer_id)
            self.mc_timer_id = None
        if self.mc_countdown_id is not None:
            self.root.after_cancel(self.mc_countdown_id)
            self.mc_countdown_id = None

        if self.begin_label:
            self.begin_label.config(text="Begin", bg="#2e8b57")

        if self.timer_label:
            try:
                val = float(self.timer_var.get())
            except ValueError:
                val = 10.0
            self.timer_label.config(text=f"{val:4.1f}")

        self.interval_dots = []
        self.draw_points = []
        self.draw_target = None
        self.draw_mode_active = False
        self.update_fretboard()
        self.update_module_label_and_bottom(initial=True)

    # -------- Chords Explore helpers --------

    def handle_chord_explore_click(self, string_num, fret):
        for n in list(self.chord_explore_notes):
            if n["string"] == string_num and n["fret"] == fret:
                self.chord_explore_notes.remove(n)
                self.refresh_chord_explore()
                return

        midi_val = self.get_note_midi_visual(string_num, fret)
        pc = midi_val % 12
        note_name = NOTES[pc]

        self.chord_explore_notes.append(
            {"string": string_num, "fret": fret, "midi": midi_val, "pc": pc, "name": note_name}
        )
        self.refresh_chord_explore()

    def refresh_chord_explore(self):
        self.interval_dots = [(n["string"], n["fret"]) for n in self.chord_explore_notes]
        self.update_fretboard()

        if not self.chord_explore_notes:
            self.show_chord_explore_message(
                "Chords Explore: click notes on the fretboard to build a voicing."
            )
            return

        pcs = sorted({n["pc"] for n in self.chord_explore_notes})
        best_name, alt_names = detect_chord_from_pitch_classes(pcs)

        if best_name is None:
            notes_str = " ".join(sorted({n["name"] for n in self.chord_explore_notes}))
            msg = f"Selected notes: {notes_str}   (no clear chord match yet)"
        else:
            msg = f"Detected chord: {best_name}"
            if alt_names:
                msg += "   /   Alternates: " + ", ".join(alt_names)

        self.show_chord_explore_message(msg)

    def show_chord_explore_message(self, text):
        self.clear_bottom_frame()

        self.result_label = tk.Label(
            self.bottom_frame,
            text=text,
            font=("Helvetica", 11),
            bg="#f0f0f0"
        )
        self.result_label.pack(side="left", padx=10)

        clear_lbl = tk.Label(
            self.bottom_frame,
            text="Clear voicing",
            bg="#7FFFD4",
            fg="black",
            padx=10,
            pady=4,
            bd=2,
            relief="raised",
            font=("Helvetica", 10, "bold"),
            cursor="hand2"
        )
        clear_lbl.pack(side="right", padx=10)

        clear_lbl.bind("<Button-1>", lambda _e: self.clear_chord_explore())
        clear_lbl.bind("<Enter>", lambda e: clear_lbl.config(relief="sunken"))
        clear_lbl.bind("<Leave>", lambda e: clear_lbl.config(relief="raised"))

    def clear_chord_explore(self):
        self.chord_explore_notes = []
        self.interval_dots = []
        self.update_fretboard()
        self.show_chord_explore_message(
            "Chords Explore: click notes on the fretboard to build a voicing."
        )

    # -------- canvas click for Explore + Draw --------

    def enter_explore_mode(self):
        module = STUDY_MODULES[self.current_module_index]

        self.interval_dots = []
        self.explore_points = []
        self.chord_explore_notes = []
        self.draw_points = []
        self.draw_target = None
        self.draw_mode_active = False

        self.update_fretboard()
        self.clear_quiz_content()

        if module == "Intervals":
            self.clear_bottom_frame()
            self.result_label = tk.Label(
                self.bottom_frame,
                text="Intervals Explore: click two notes on the fretboard to display the interval.",
                font=("Helvetica", 11),
                bg="#f0f0f0"
            )
            self.result_label.pack(side="left", padx=10)
        elif module == "Chords":
            self.show_chord_explore_message(
                "Chords Explore: click notes on the fretboard to build a voicing."
            )
        else:
            self.clear_bottom_frame()
            self.result_label = tk.Label(
                self.bottom_frame,
                text=f"{module} Explore: not implemented yet. Fretboard is still clickable.",
                font=("Helvetica", 11),
                bg="#f0f0f0"
            )
            self.result_label.pack(side="left", padx=10)

    def on_canvas_click(self, event):
        if not (self.board_left and self.string_ys):
            return

        num_strings = 6
        fret_spacing = (self.right_margin - self.board_left) / float(self.fret_count + 1)
        string_spacing = (self.string_bottom - self.string_top) / (num_strings - 1)

        left_bound = self.board_left
        right_bound = self.board_left + (self.fret_count + 1) * fret_spacing

        if not (left_bound <= event.x <= right_bound and
                self.string_top - 10 <= event.y <= self.string_bottom + 10):
            return

        offset_x = event.x - self.board_left
        fret = int(offset_x // fret_spacing)
        fret = max(0, min(self.fret_count, fret))

        offset_y = event.y - self.string_top
        s_index = int(round(offset_y / string_spacing))
        s_index = max(0, min(num_strings - 1, s_index))
        string_num = s_index + 1

        midi_val = self.get_note_midi_visual(string_num, fret)
        self.play_note_midi(midi_val)

        module = STUDY_MODULES[self.current_module_index]

        if self.mode == "explore":
            if module == "Intervals":
                if len(self.explore_points) >= 2:
                    self.explore_points = []
                self.explore_points.append((string_num, fret))

                if len(self.explore_points) == 2:
                    (s1, f1), (s2, f2) = self.explore_points
                    name = self.compute_interval_name(s1, f1, s2, f2)
                    self.interval_dots = [(s1, f1), (s2, f2)]
                    self.update_fretboard()
                    if self.result_label is None:
                        self.result_label = tk.Label(self.bottom_frame, font=("Helvetica", 11), bg="#f0f0f0")
                        self.result_label.pack(side="left", padx=10)
                    self.result_label.config(
                        text=f"Explore interval: {name}  (S{s1}, F{f1}) – (S{s2}, F{f2})",
                        fg="black"
                    )
                else:
                    self.interval_dots = [self.explore_points[0]]
                    self.update_fretboard()
                    if self.result_label:
                        self.result_label.config(
                            text="First note selected. Click a second note.",
                            fg="black"
                        )

            elif module == "Chords":
                self.handle_chord_explore_click(string_num, fret)
            else:
                return

        elif self.mode == "quiz" and self.quiz_running and self.quiz_type_var.get() == "Draw":
            if module == "Intervals":
                self.handle_interval_draw_click(string_num, fret)
            elif module == "Chords":
                self.handle_chord_draw_click(string_num, fret)
            elif module == "Arpeggios":
                self.handle_arpeggio_draw_click(string_num, fret)
            else:
                return
        else:
            return

    # -------- canvas / fretboard drawing --------

    def on_canvas_resize(self, event):
        self.build_fretboard(event.width, event.height)

    def build_fretboard(self, width=None, height=None):
        if not self.neck_canvas:
            return

        self.neck_canvas.delete("board")
        width = width or self.neck_canvas.winfo_width() or 800
        height = height or self.neck_canvas.winfo_height() or 260

        self.left_margin = 20
        self.right_margin = width - 20
        self.top_margin = int(height * 0.2)
        self.bottom_margin = int(height * 0.8)

        self.board_left = self.left_margin + self.tuner_region_width
        self.fret_count = max(1, min(int(self.fret_var.get()), 24))
        playable_width = self.right_margin - self.board_left
        fret_spacing = playable_width / float(self.fret_count + 1)

        num_strings = 6

        self.neck_canvas.create_rectangle(
            self.left_margin, self.top_margin,
            self.right_margin, self.bottom_margin,
            fill="#d9b384",
            outline="#b58b5a",
            tags="board"
        )

        board_h = self.bottom_margin - self.top_margin
        margin_factor = 0.05
        self.string_top = self.top_margin + int(board_h * margin_factor)
        self.string_bottom = self.bottom_margin - int(board_h * margin_factor)

        string_spacing = (self.string_bottom - self.string_top) / (num_strings - 1)

        self.string_ys = []
        for i in range(num_strings):
            y = self.string_top + i * string_spacing
            self.string_ys.append(y)
            if i < len(self.tuner_windows):
                self.neck_canvas.coords(
                    self.tuner_windows[i],
                    self.left_margin + 5,
                    y
                )

        nut_x = self.board_left + fret_spacing
        self.neck_canvas.create_line(
            nut_x, self.top_margin, nut_x, self.bottom_margin,
            width=6, fill="#333333", tags="board"
        )

        for f in range(1, self.fret_count + 1):
            boundary_index = f + 1
            x = self.board_left + boundary_index * fret_spacing
            self.neck_canvas.create_line(
                x, self.top_margin, x, self.bottom_margin,
                width=6, fill="#b0b0b0", tags="board"
            )
            self.neck_canvas.create_line(
                x, self.top_margin, x, self.bottom_margin,
                width=3, fill="#f0f0f0", tags="board"
            )

        for f in range(0, self.fret_count + 1):
            center_x = self.board_left + (f + 0.5) * fret_spacing
            self.neck_canvas.create_text(
                center_x, self.top_margin - 12,
                text=str(f),
                font=("Helvetica", 10, "bold"),
                tags="board"
            )

        self.draw_fret_markers(fret_spacing)

        string_widths = [2.0, 2.4, 2.8, 3.2, 3.6, 4.2]
        for i, y in enumerate(self.string_ys):
            base_width = string_widths[i]
            self.neck_canvas.create_line(
                self.board_left, y, self.right_margin, y,
                width=base_width, fill="#444444", tags="board"
            )
        for i, y in enumerate(self.string_ys):
            base_width = string_widths[i]
            self.neck_canvas.create_line(
                self.board_left, y, self.right_margin, y,
                width=max(1, base_width - 1), fill="#9c9c9c", tags="board"
            )

        self.draw_interval_dots()

    def draw_pearl_dot(self, x, y, r_outer=9):
        r_mid = int(r_outer * 0.7)
        r_inner = int(r_outer * 0.4)
        self.neck_canvas.create_oval(
            x - r_outer, y - r_outer,
            x + r_outer, y + r_outer,
            fill="#cfcfcf", outline="#b0b0b0", tags="board"
        )
        self.neck_canvas.create_oval(
            x - r_mid, y - r_mid,
            x + r_mid, y + r_mid,
            fill="#f3f3f3", outline="", tags="board"
        )
        self.neck_canvas.create_oval(
            x - r_inner, y - r_inner,
            x + r_inner, y + r_inner,
            fill="#ffffff", outline="", tags="board"
        )

    def draw_fret_markers(self, fret_spacing):
        if not self.string_ys:
            return
        mid_y = (self.string_ys[0] + self.string_ys[-1]) / 2
        y_top_pair = (self.string_ys[1] + self.string_ys[2]) / 2
        y_bottom_pair = (self.string_ys[3] + self.string_ys[4]) / 2

        for fret in self.single_fret_markers:
            if 0 <= fret <= self.fret_count:
                x = self.board_left + (fret + 0.5) * fret_spacing
                self.draw_pearl_dot(x, mid_y)

        for fret in self.double_fret_markers:
            if 0 <= fret <= self.fret_count:
                x = self.board_left + (fret + 0.5) * fret_spacing
                self.draw_pearl_dot(x, y_top_pair)
                self.draw_pearl_dot(x, y_bottom_pair)

    def draw_interval_dots(self):
        if not self.interval_dots:
            return
        num_strings = 6
        fret_spacing = (self.right_margin - self.board_left) / float(self.fret_count + 1)
        string_spacing = (self.string_bottom - self.string_top) / (num_strings - 1)

        for string_num, fret in self.interval_dots:
            string_num = max(1, min(num_strings, string_num))
            fret = max(0, min(self.fret_count, fret))

            y = self.string_top + (string_num - 1) * string_spacing
            x = self.board_left + (fret + 0.5) * fret_spacing

            r = 10
            self.neck_canvas.create_oval(
                x - r, y - r, x + r, y + r,
                fill="black", outline="", tags="board"
            )

            if self.show_note_names.get():
                open_midi = self.get_open_midi_for_string(string_num - 1)
                midi_val = open_midi + fret
                name = NOTES[midi_val % 12]
                self.neck_canvas.create_text(
                    x, y,
                    text=name,
                    font=("Helvetica", 8, "bold"),
                    fill="white",
                    tags="board"
                )

    def update_fretboard(self):
        self.build_fretboard()


if __name__ == "__main__":
    root = tk.Tk()
    app = GuitarPracticeApp(root)
    root.mainloop()
