# theory.py

# ----------------- Music data -----------------

NOTES = ["C", "C#", "D", "D#", "E", "F",
         "F#", "G", "G#", "A", "A#", "B"]

NOTE_TO_INDEX = {n: i for i, n in enumerate(NOTES)}

# Strings from TOP to BOTTOM: E4, B3, G3, D3, A2, E2
DEFAULT_TUNINGS = ["E", "B", "G", "D", "A", "E"]
BASE_MIDI = [64, 59, 55, 50, 45, 40]

INTERVAL_NAMES = {
    0: "unison",
    1: "minor 2nd",
    2: "major 2nd",
    3: "minor 3rd",
    4: "major 3rd",
    5: "perfect 4th",
    6: "tritone",
    7: "perfect 5th",
    8: "minor 6th",
    9: "major 6th",
    10: "minor 7th",
    11: "major 7th",
    12: "octave",
}

CHORD_QUALITIES = {
    "major":           [0, 4, 7],
    "minor":           [0, 3, 7],
    "diminished":      [0, 3, 6],
    "augmented":       [0, 4, 8],
    "sus2":            [0, 2, 7],
    "sus4":            [0, 5, 7],
    "major 7":         [0, 4, 7, 11],
    "dominant 7":      [0, 4, 7, 10],
    "minor 7":         [0, 3, 7, 10],
    "half-diminished 7": [0, 3, 6, 10],
    "diminished 7":    [0, 3, 6, 9],
    "6":               [0, 4, 7, 9],
    "minor 6":         [0, 3, 7, 9],
    "add9":            [0, 4, 7, 14],
    "minor add9":      [0, 3, 7, 14],
}

ALL_CHORD_NAMES = [
    f"{root} {quality}"
    for root in NOTES
    for quality in CHORD_QUALITIES.keys()
]

ALL_ARPEGGIO_NAMES = [f"{name} arpeggio" for name in ALL_CHORD_NAMES]


def midi_to_freq(midi_number: int) -> float:
    """Convert a MIDI number to frequency in Hz."""
    return 440.0 * (2.0 ** ((midi_number - 69) / 12.0))


def chord_notes(root: str, quality: str):
    """Return note names for the chord root + quality."""
    base = NOTE_TO_INDEX[root]
    return [NOTES[(base + s) % 12] for s in CHORD_QUALITIES[quality]]


def chord_notes_from_name(chord_name: str):
    """Parse 'C major 7' → ('C', 'major 7') and return chord notes."""
    root, quality = chord_name.split(" ", 1)
    return chord_notes(root, quality)


def arpeggio_to_chord_name(arp_name: str) -> str:
    """'C major 7 arpeggio' → 'C major 7'."""
    if arp_name.endswith(" arpeggio"):
        return arp_name[:-len(" arpeggio")]
    return arp_name


def detect_chord_from_pitch_classes(pcs):
    """
    Given a sorted list of unique pitch classes [0..11],
    return (best_name, [alt_names]) or (None, []) if no clear match.
    """
    if not pcs:
        return None, []

    candidates = []

    # Only consider roots that are actually in the selection for now
    for root_pc in pcs:
        rel_set = sorted(((p - root_pc) % 12) for p in pcs)
        rel_set_unique = set(rel_set)

        if 0 not in rel_set_unique:
            continue

        for quality_name, intervals in CHORD_QUALITIES.items():
            # Work mod 12 for detection (handles add9, etc.)
            formula_mod = {i % 12 for i in intervals}

            common = len(rel_set_unique & formula_mod)
            if common < 2:
                # not enough overlap to be a sensible match
                continue

            missing = len(formula_mod - rel_set_unique)
            extra = len(rel_set_unique - formula_mod)

            # crude scoring: reward matches, penalize missing and extra tones
            score = common * 2 - missing - 0.5 * extra
            if score <= 0:
                continue

            root_name = NOTES[root_pc]
            chord_name = f"{root_name} {quality_name}"
            candidates.append((score, chord_name))

    if not candidates:
        return None, []

    candidates.sort(reverse=True, key=lambda x: x[0])
    best_score = candidates[0][0]
    best_group = [name for score, name in candidates if score == best_score]

    best_name = best_group[0]
    alt_names = best_group[1:5]  # up to 4 alternates
    return best_name, alt_names
