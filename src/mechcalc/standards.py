"""Standard-part tables: metric threads, parallel keys, roller chains, timing belts, V-belts,
bolt property classes.

Every row comes from an openly accessible document that was read when the table was written,
and carries that document and the page or table it was read from. Nothing is fetched at run
time. A value comes back as an input ready for ``calculate``:

    "1.5 mm (standard: ISO 261/262 coarse pitch, M10)"

``calculate`` records such an input as ``standard`` provenance (not ``assumed``), keeping the
text after "standard:" as its source reference, and the calculation sheet shows it that way.

Values marked "computed" in a row are not read from a table: they follow from the tabulated
values by the relation named in the label (the ISO basic thread profile). Everything else is
copied as printed in the cited document.
"""

from __future__ import annotations

import math
import re
from typing import Any

ACCESSED = "2026-12-28"

DOCUMENTS: dict[str, dict[str, str]] = {
    "wikipedia-iso-thread": {
        "title": "ISO metric screw thread",
        "publisher": "Wikipedia",
        "revision": "oldid 1381962783 (2026-10-25)",
        "url": "https://en.wikipedia.org/w/index.php?title=ISO_metric_screw_thread&oldid=1381962783",
    },
    "engineeringtoolbox-iso724": {
        "title": "ISO 724 - Metric Threads",
        "publisher": "The Engineering ToolBox",
        "url": "https://www.engineeringtoolbox.com/metric-threads-d_777.html",
    },
    "fasten-din6885-1": {
        "title": "DIN 6885-1 Parallel keys - Dimensions & Specs (DIN 6885-1:1968-08, withdrawn)",
        "publisher": "fasten.it",
        "url": "https://fasten.it/en/norms/norm/din_6885-1",
    },
    "ganter-din6885": {
        "title": "DIN 6885 Keyway, Key Details, High Type (extract page 1)",
        "publisher": "Otto Ganter GmbH, technical information",
        "url": "https://live-katalog.ganternorm.com/pdf/ganter/en/6885_1.pdf",
    },
    "bep-dunlop-roller-chain": {
        "title": "Roller chain DIN 8187 - ISO/R 606, British Standard roller chain",
        "publisher": "BEP Ltd (Dunlop BTL roller chain data sheet)",
        "url": "https://bepltd.com/cdn/shop/files/BS-ROLLER-CHAIN.pdf",
    },
    "wikipedia-roller-chain": {
        "title": "Roller chain",
        "publisher": "Wikipedia",
        "revision": "oldid 1363315204 (2026-07-09)",
        "url": "https://en.wikipedia.org/w/index.php?title=Roller_chain&oldid=1363315204",
    },
    "gates-belt-id-chart": {
        "title": "Belt I.D. Chart (form 12998-J, Nov 2018)",
        "publisher": "Gates Corporation",
        "url": "https://gates.com/content/dam/documents-library/application-specs/gatescorporationbeltidchart.pdf",
    },
    "chiorino-timing-belts": {
        "title": "Timing belts (catalogue, EN, 2025)",
        "publisher": "Chiorino S.p.A.",
        "url": "https://www.chiorino.com/public/pdf/Catalogues/Chiorino_Timing_belts-EN.pdf",
    },
    "texasbelting-pitch-chart": {
        "title": "Timing Belt Pitch Chart & Size Reference",
        "publisher": "Texas Belting and Supply",
        "url": "https://texasbelting.com/pages/timing-belt-pitch-chart",
    },
    "tameson-v-belt": {
        "title": "V-Belt - How it Works (A. T. Joy, 2022-04-09)",
        "publisher": "Tameson",
        "url": "https://tameson.com/pages/v-belt-overview",
    },
    "wikipedia-belt": {
        "title": "Belt (mechanical)",
        "publisher": "Wikipedia",
        "revision": "oldid 1384833754 (2026-11-10)",
        "url": "https://en.wikipedia.org/w/index.php?title=Belt_(mechanical)&oldid=1384833754",
    },
    "iteh-iso898-1": {
        "title": "ISO 898-1:2013 (fifth edition), Mechanical properties of fasteners made of carbon "
        "steel and alloy steel - Part 1: Bolts, screws and studs (preview)",
        "publisher": "iTeh Standards",
        "url": "https://cdn.standards.iteh.ai/samples/60610/e211f7b6697643f192d041ceceb1f2be/"
        "ISO-898-1-2013.pdf",
    },
}


class StandardLookupError(LookupError):
    """A table or key that is not in the data; the message says what is."""


def _num(value: float) -> str:
    return f"{value:.10g}"


def _cite(document: str, locator: str) -> str:
    doc = DOCUMENTS[document]
    revision = f", {doc['revision']}" if doc.get("revision") else ""
    return f"{doc['publisher']}, '{doc['title']}'{revision}: {locator}. {doc['url']}"


# --- ISO metric threads --------------------------------------------------------------------

# ISO 262 selected sizes, as tabulated on the cited Wikipedia page (section 'Preferred sizes').
# diameter: (series, coarse pitch, fine pitches)
_THREADS: dict[float, tuple[str, float, tuple[float, ...]]] = {
    1.6: ("R10", 0.35, (0.2,)),
    1.8: ("R20", 0.35, (0.2,)),
    2: ("R10", 0.4, (0.25,)),
    2.5: ("R10", 0.45, (0.35,)),
    3: ("R10", 0.5, (0.35,)),
    3.5: ("R20", 0.6, (0.35,)),
    4: ("R10", 0.7, (0.5,)),
    5: ("R10", 0.8, (0.5,)),
    6: ("R10", 1, (0.75,)),
    7: ("R20", 1, (0.75,)),
    8: ("R10", 1.25, (1, 0.75)),
    10: ("R10", 1.5, (1.25, 1)),
    12: ("R10", 1.75, (1.5, 1.25)),
    14: ("R20", 2, (1.5,)),
    16: ("R10", 2, (1.5,)),
    18: ("R20", 2.5, (2, 1.5)),
    20: ("R10", 2.5, (2, 1.5)),
    22: ("R20", 2.5, (2, 1.5)),
    24: ("R10", 3, (2,)),
    27: ("R20", 3, (2,)),
    30: ("R10", 3.5, (2,)),
    33: ("R20", 3.5, (2,)),
    36: ("R10", 4, (3,)),
    39: ("R20", 4, (3,)),
    42: ("R10", 4.5, (3,)),
    45: ("R20", 4.5, (3,)),
    48: ("R10", 5, (3,)),
    52: ("R20", 5, (4,)),
    56: ("R10", 5.5, (4,)),
    60: ("R20", 5.5, (4,)),
    64: ("R10", 6, (4,)),
}

# ISO 68-1 basic profile with H = (√3/2)·P: d2 = d − (3/4)H·... written as factors of P.
_SQRT3 = math.sqrt(3.0)
_PITCH_DIAMETER = 3 * _SQRT3 / 8  # d2 = d − 0.649519·P
_INTERNAL_MINOR = 5 * _SQRT3 / 8  # D1 = d − 1.082532·P
_EXTERNAL_ROOT = 17 * _SQRT3 / 24  # d3 = d − 1.226869·P
_STRESS = 13 * _SQRT3 / 24  # (d2 + d3)/2 = d − 0.938194·P

_THREAD_TABLE = (
    "section 'Preferred sizes', table 'ISO 262 selected sizes for screws, bolts and nuts'"
)
_THREAD_PROFILE = "section 'Basic profile' (D_p = D_maj − 0.649519·P, D_min = D_maj − 1.082532·P)"


def _thread_rows() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for d, (series, coarse, fines) in _THREADS.items():
        for pitch in (coarse, *fines):
            kind = "coarse" if pitch == coarse else "fine"
            key = f"M{_num(d)}" if kind == "coarse" else f"M{_num(d)}x{_num(pitch)}"
            name = key if kind == "fine" else f"{key} (M{_num(d)}x{_num(pitch)})"
            rows[key] = {
                "values": {
                    "nominalDiameter": (d, "mm", f"ISO 261/262 nominal diameter, {key}"),
                    "pitch": (pitch, "mm", f"ISO 261/262 {kind} pitch, {key}"),
                    "pitchDiameter": (
                        round(d - _PITCH_DIAMETER * pitch, 3),
                        "mm",
                        f"ISO basic profile d2 = d − 0.649519·P, {key}",
                    ),
                    "minorDiameterInternal": (
                        round(d - _INTERNAL_MINOR * pitch, 3),
                        "mm",
                        f"ISO basic profile D1 = d − 1.082532·P, {key}",
                    ),
                    "minorDiameterExternal": (
                        round(d - _EXTERNAL_ROOT * pitch, 3),
                        "mm",
                        f"ISO basic profile d3 = d − 1.226869·P (computed), {key}",
                    ),
                    "tensileStressArea": (
                        round(math.pi / 4 * (d - _STRESS * pitch) ** 2, 2),
                        "mm²",
                        f"As = π/4·(d − 0.938194·P)² (computed), {key}",
                    ),
                },
                "info": {"thread": name, "pitch series": kind, "size choice": series},
                "use_with": {
                    "joint.metric-thread-stress-area.v1": ["nominalDiameter", "pitch"],
                },
                "sources": [
                    _cite("wikipedia-iso-thread", _THREAD_TABLE + " (diameter and pitch)"),
                    _cite("wikipedia-iso-thread", _THREAD_PROFILE),
                ],
            }
    return rows


_THREAD_NOTES = [
    "Pitches are the ISO 262 selected sizes; ISO 261 lists further fine pitches not tabulated "
    "here.",
    "pitchDiameter and minorDiameterInternal are basic (zero-tolerance) diameters from the "
    "ISO 68-1 profile relations on the cited page; minorDiameterExternal (d3, root of the "
    "bolt thread) and tensileStressArea are computed with the relations in "
    "joint.metric-thread-stress-area.v1. They are basic sizes, not tolerance limits.",
    "Cross-check: The Engineering ToolBox ('ISO 724 - Metric Threads', tables 'Metric Coarser "
    "Threads' and 'Metric Finer Threads') lists As = 58.0 mm² for M10 and 61.2 mm² for "
    "M10x1.25; this table gives 57.99 and 61.20.",
]


# --- Parallel keys (DIN 6885-1) ------------------------------------------------------------

# (over, up to, b, h, t1 shaft, t2 hub) as printed on fasten.it, DIN 6885-1:1968-08.
_KEYS: list[tuple[float, float, float, float, float, float]] = [
    (6, 8, 2, 2, 1.2, 1),
    (8, 10, 3, 3, 1.8, 1.4),
    (10, 12, 4, 4, 2.5, 1.8),
    (12, 17, 5, 5, 3, 2.3),
    (17, 22, 6, 6, 3.5, 2.8),
    (22, 30, 8, 7, 4, 3.3),
    (30, 38, 10, 8, 5, 3.3),
    (38, 44, 12, 8, 5, 3.3),
    (44, 50, 14, 9, 5.5, 3.8),
    (50, 58, 16, 10, 6, 4.3),
    (58, 65, 18, 11, 7, 4.4),
    (65, 75, 20, 12, 7.5, 4.9),
    (75, 85, 22, 14, 9, 5.4),
    (85, 95, 25, 14, 9, 5.4),
    (95, 110, 28, 16, 10, 6.4),
    (110, 130, 32, 18, 11, 7.4),
    (130, 150, 36, 20, 12, 8.4),
    (150, 170, 40, 22, 13, 9.4),
    (170, 200, 45, 25, 15, 10.4),
    (200, 230, 50, 28, 17, 11.4),
    (230, 260, 56, 32, 20, 12.4),
    (260, 290, 63, 32, 20, 12.4),
    (290, 330, 70, 36, 22, 14.4),
    (330, 380, 80, 40, 25, 15.4),
    (380, 440, 90, 45, 28, 17.4),
    (440, 500, 100, 50, 31, 19.5),
]

# Nominal lengths with a listed mass in the fasten.it 'form B' mass tables (commercial items).
_KEY_LENGTHS: dict[str, list[int]] = {
    "2x2": [6, 8, 10, 12, 14, 16, 18, 20],
    "3x3": [6, 8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36],
    "4x4": [8, 10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 45],
    "5x5": [10, 12, 14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 45, 50, 56],
    "6x6": [14, 16, 18, 20, 22, 25, 28, 32, 36, 40, 45, 50, 56, 63, 70],
    "8x7": [18, 20, 22, 25, 28, 32, 36, 40, 45, 50, 56, 63, 70, 80, 90],
    "10x8": [22, 25, 28, 32, 36, 40, 45, 50, 56, 63, 70, 80, 90, 100, 110],
    "12x8": [28, 32, 36, 40, 45, 50, 56, 63, 70, 80, 90, 100, 110, 125, 140],
    "14x9": [36, 40, 45, 50, 56, 63, 70, 80, 90, 100, 110, 125, 140, 160],
    "16x10": [45, 50, 56, 63, 70, 80, 90, 100, 110, 125, 140, 160, 180],
    "18x11": [50, 56, 63, 70, 80, 90, 100, 110, 125, 140, 160, 180, 200],
    "20x12": [56, 63, 70, 80, 90, 100, 110, 125, 140, 160, 180, 200, 220],
    "22x14": [63, 70, 80, 90, 100, 110, 125, 140, 160, 180, 200, 220, 250],
    "25x14": [70, 80, 90, 100, 110, 125, 140, 160, 180, 200, 220, 250, 280],
    "28x16": [80, 90, 100, 110, 125, 140, 160, 180, 200, 220, 250, 280, 315],
    "32x18": [90, 100, 110, 125, 140, 160, 180, 200, 220, 250, 280, 315, 355],
    "36x20": [100, 110, 125, 140, 160, 180, 200, 220, 250, 280, 315, 355, 400],
    "40x22": [110, 125, 140, 160, 180, 200, 220, 250, 280, 315, 355, 400],
    "45x25": [125, 140, 160, 180, 200, 220, 250, 280, 315, 355, 400],
    "50x28": [140, 160, 180, 200, 220, 250, 280, 315, 355, 400],
    "56x32": [160, 180, 200, 220, 250, 280, 315, 355, 400],
    "63x32": [180, 200, 220, 250, 280, 315, 355, 400],
    "70x36": [200, 220, 250, 280, 315, 355, 400],
    "80x40": [220, 250, 280, 315, 355, 400],
    "90x45": [250, 280, 315, 355, 400],
    "100x50": [280, 315, 355, 400],
}

_KEY_DIMENSIONS = (
    "tables 'Dimensions in mm - source DIN 6885-1' (key width b, key height h, shaft diameters "
    "d1 over÷to, depth t1, groove depth t2)"
)
_KEY_MASSES = "tables 'DIN 6885-1 form B - ≈ weight in kg x1000 pcs' (nominal length l)"


def _key_rows() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for over, upto, b, h, t1, t2 in _KEYS:
        key = f"{_num(b)}x{_num(h)}"
        lengths = _KEY_LENGTHS[key]
        tag = f"DIN 6885-1:1968 key {key}"
        sources = [
            _cite("fasten-din6885-1", _KEY_DIMENSIONS),
            _cite("fasten-din6885-1", _KEY_MASSES),
        ]
        if upto <= 44:
            sources.append(
                _cite("ganter-din6885", "page 2078, table d / b / h / t2 / t4 (agrees, d 6–44 mm)")
            )
        rows[key] = {
            "values": {
                "keyWidth": (b, "mm", f"{tag} width b"),
                "keyHeight": (h, "mm", f"{tag} height h"),
                "shaftKeywayDepth": (t1, "mm", f"{tag} shaft keyway depth t1"),
                "hubKeywayDepth": (t2, "mm", f"{tag} hub keyway depth t2"),
                "keyLengthMin": (lengths[0], "mm", f"{tag} shortest listed length"),
                "keyLengthMax": (lengths[-1], "mm", f"{tag} longest listed length"),
            },
            "info": {
                "key": f"{_num(b)} × {_num(h)} (b × h)",
                "shaft diameter": (
                    f"{_num(over)} to {_num(upto)} mm"
                    if over == _KEYS[0][0]
                    else f"over {_num(over)} up to {_num(upto)} mm"
                ),
                "listed lengths (mm)": ", ".join(str(n) for n in lengths),
            },
            "range_mm": (over, upto),
            "use_with": {"key.parallel-key-stress.v1": ["keyWidth", "keyHeight"]},
            "sources": sources,
        }
    return rows


_KEY_NOTES = [
    "Dimensions are those of DIN 6885-1:1968-08 as printed by fasten.it; that edition is "
    "withdrawn (current: DIN 6885-1:2021-11, not openly available). Check the current edition "
    "or the key supplier before release.",
    "t1 is the keyway depth in the shaft, t2 the depth in the hub. The Ganter extract gives the "
    "same depths for shafts 6–44 mm, with depth tolerances +0.1 mm for small shafts and +0.2 mm "
    "from d = 25 mm (per diameter in the extract), and hub/shaft slot widths P9/P9 for a tight "
    "fit, JS9/N9 for a loose fit, D10/H9 for sliding.",
    "keyLengthMin / keyLengthMax and the listed lengths are the nominal lengths that have a "
    "mass in the form B mass tables (commercial items); the source gives no other length rule.",
    "Key by size ('8x7') or by shaft diameter ('30 mm'): a diameter on a range boundary takes "
    "the smaller key (ranges are 'over … up to').",
]


# --- Roller chains -------------------------------------------------------------------------

# Simplex rows of the BS (ISO 606 B-series) table: pitch P, roller diameter A, width between
# inner plates B, minimum tensile strength (kN).
_CHAINS_B: dict[str, tuple[float, float, float, float]] = {
    "04B": (6.000, 4.00, 2.80, 3.00),
    "05B": (8.000, 5.00, 3.00, 5.00),
    "06B": (9.525, 6.35, 5.72, 9.00),
    "08B": (12.700, 8.51, 7.75, 18.00),
    "10B": (15.875, 10.16, 9.65, 22.40),
    "12B": (19.050, 12.07, 11.68, 29.00),
    "16B": (25.400, 15.88, 17.02, 60.00),
    "20B": (31.750, 19.05, 19.56, 95.00),
    "24B": (38.100, 25.40, 25.40, 160.00),
    "28B": (44.450, 27.94, 30.99, 200.00),
    "32B": (50.800, 29.21, 30.99, 250.00),
    "40B": (63.500, 39.37, 38.10, 355.00),
    "48B": (76.200, 48.26, 45.72, 560.00),
}

# ANSI B29.1-2011 as tabulated on Wikipedia: pitch (in), maximum roller diameter (in),
# minimum ultimate tensile strength (lb), and the nominal width between link plates (in).
_CHAINS_ANSI: dict[str, tuple[float, float, float, float | None]] = {
    "25": (0.250, 0.130, 780, 1 / 8),
    "35": (0.375, 0.200, 1760, 3 / 16),
    "40": (0.500, 0.312, 3125, 5 / 16),
    "41": (0.500, 0.306, 1500, 1 / 4),
    "50": (0.625, 0.400, 4880, 3 / 8),
    "60": (0.750, 0.469, 7030, 1 / 2),
    "80": (1.000, 0.625, 12500, 5 / 8),
    "100": (1.250, 0.750, 19531, None),
    "120": (1.500, 0.875, 28125, None),
    "140": (1.750, 1.000, 38280, None),
    "160": (2.000, 1.125, 50000, None),
    "180": (2.250, 1.460, 63280, None),
    "200": (2.500, 1.562, 78175, None),
    "240": (3.000, 1.875, 112500, None),
}

_CHAIN_B_TABLE = (
    "page 1, table 'British Standard roller chain', SIMPLEX rows (P, A roller diameter, "
    "B width between inner plates, minimum tensile strength)"
)
_CHAIN_ANSI_TABLE = (
    "section 'Chain standards', table 'ASME/ANSI B29.1-2011 Roller chain standard sizes'"
)
_CHAIN_ANSI_WIDTH = "section 'Chain standards', second table (Width (inches))"


def _chain_rows() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for key, (p, roller, inner, strength) in _CHAINS_B.items():
        tag = f"ISO 606 {key}-1"
        rows[key] = {
            "values": {
                "chainPitch": (p, "mm", f"{tag} pitch"),
                "rollerDiameter": (roller, "mm", f"{tag} roller diameter"),
                "innerWidth": (inner, "mm", f"{tag} width between inner plates"),
                "minimumTensileStrength": (strength, "kN", f"{tag} minimum tensile strength"),
            },
            "info": {"chain": f"{key}-1 (simplex, ISO 606 B series / DIN 8187)"},
            "use_with": {"chain.drive-geometry.v1": ["chainPitch"]},
            "sources": [_cite("bep-dunlop-roller-chain", _CHAIN_B_TABLE)],
        }
    for key, (p, roller, strength, width) in _CHAINS_ANSI.items():
        tag = f"ANSI B29.1 No. {key}"
        values: dict[str, tuple[float, str, str]] = {
            "chainPitch": (p, "in", f"{tag} pitch"),
            "rollerDiameter": (roller, "in", f"{tag} maximum roller diameter"),
            "minimumTensileStrength": (strength, "lbf", f"{tag} minimum ultimate tensile"),
        }
        sources = [_cite("wikipedia-roller-chain", _CHAIN_ANSI_TABLE)]
        if width is not None:
            values["innerWidth"] = (width, "in", f"{tag} nominal width between link plates")
            sources.append(_cite("wikipedia-roller-chain", _CHAIN_ANSI_WIDTH))
        info = {"chain": f"ANSI No. {key} (simplex)"}
        if key == "35":
            info["note"] = "rollerless bushing chain: rollerDiameter is the bushing diameter"
        if key == "41":
            info["note"] = "lightweight chain"
        rows[key] = {
            "values": values,
            "info": info,
            "use_with": {"chain.drive-geometry.v1": ["chainPitch"]},
            "sources": sources,
        }
    return rows


_CHAIN_NOTES = [
    "B series (keys like '08B'): the BEP / Dunlop BTL data sheet for DIN 8187 - ISO/R 606 "
    "chain, simplex rows; the sheet also lists duplex and triplex strengths.",
    "ANSI series (keys like '40'): ASME/ANSI B29.1-2011 values as tabulated on Wikipedia. The "
    "width between link plates is a nominal fraction of an inch and is listed only up to No. 80.",
    "Tensile strength is the breaking load, not a working load: chain.working-load-safety.v1 "
    "takes the manufacturer's rated (working) load instead.",
]


# --- Timing belts --------------------------------------------------------------------------

_GATES_TIMING = "page 1, 'PowerGrip Timing Belts', Standard Widths (in.) and pitch A"
_GATES_HTD = "page 1, 'PowerGrip HTD Belts', Standard Widths and pitch A"
_TEXAS_MASTER = "table 'Master Pitch Chart: All Profiles' (Pitch, Metric Equiv., Standard Widths)"
# profile: (pitch, unit, width unit, widths, family, pitch source, widths source)
_BELTS: dict[str, tuple[Any, ...]] = {
    "MXL": (
        0.080,
        "in",
        "in",
        (0.125, 0.1875, 0.25),
        "imperial trapezoidal",
        ("gates-belt-id-chart", _GATES_TIMING),
        ("gates-belt-id-chart", _GATES_TIMING),
    ),
    "XL": (
        0.200,
        "in",
        "in",
        (0.25, 0.375),
        "imperial trapezoidal",
        ("gates-belt-id-chart", _GATES_TIMING),
        ("gates-belt-id-chart", _GATES_TIMING),
    ),
    "L": (
        0.375,
        "in",
        "in",
        (0.5, 0.75, 1),
        "imperial trapezoidal",
        ("gates-belt-id-chart", _GATES_TIMING),
        ("gates-belt-id-chart", _GATES_TIMING),
    ),
    "T5": (
        5,
        "mm",
        "mm",
        (10, 16, 25, 32, 50, 75, 100),
        "metric trapezoidal",
        ("chiorino-timing-belts", "page 15, T5 technical data, Pitch"),
        ("chiorino-timing-belts", "page 15, T5 technical data, Standard width (mm)"),
    ),
    "T10": (
        10,
        "mm",
        "mm",
        (12, 16, 25, 32, 40, 50, 75, 100, 150),
        "metric trapezoidal",
        ("chiorino-timing-belts", "page 16, T10 technical data, Pitch"),
        ("chiorino-timing-belts", "page 16, T10 technical data, Standard width (mm)"),
    ),
    "AT5": (
        5,
        "mm",
        "mm",
        (10, 16, 25, 32, 50, 75, 100),
        "metric trapezoidal (AT)",
        ("chiorino-timing-belts", "page 19, AT5 technical data, Pitch"),
        ("chiorino-timing-belts", "page 19, AT5 technical data, Standard width (mm)"),
    ),
    "HTD 3M": (
        3,
        "mm",
        "mm",
        (6, 9, 15),
        "HTD curvilinear",
        ("gates-belt-id-chart", _GATES_HTD),
        ("gates-belt-id-chart", _GATES_HTD),
    ),
    "HTD 5M": (
        5,
        "mm",
        "mm",
        (9, 15, 25),
        "HTD curvilinear",
        ("gates-belt-id-chart", _GATES_HTD),
        ("gates-belt-id-chart", _GATES_HTD),
    ),
    "HTD 8M": (
        8,
        "mm",
        "mm",
        (20, 30, 50, 85),
        "HTD curvilinear",
        ("gates-belt-id-chart", _GATES_HTD),
        ("gates-belt-id-chart", _GATES_HTD),
    ),
    "GT2 2mm": (
        2,
        "mm",
        "mm",
        (6, 9),
        "GT curvilinear",
        ("texasbelting-pitch-chart", _TEXAS_MASTER),
        ("texasbelting-pitch-chart", _TEXAS_MASTER),
    ),
}


def _belt_rows() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for key, (pitch, unit, wunit, widths, family, psrc, wsrc) in _BELTS.items():
        sources = [_cite(*psrc)] + ([] if wsrc == psrc else [_cite(*wsrc)])
        info = {
            "profile": f"{key} ({family})",
            "standard widths": ", ".join(f"{_num(w)} {wunit}" for w in widths),
        }
        if key == "T5" or key == "T10" or key == "AT5":
            info["widths note"] = "open-end polyurethane belting widths (Chiorino)"
        rows[key] = {
            "values": {"beltPitch": (pitch, unit, f"{key} timing belt pitch")},
            "info": info,
            "use_with": {"belt.timing-belt-geometry.v1": ["beltPitch"]},
            "sources": sources,
        }
    return rows


_BELT_NOTES = [
    "Pitch is fixed by the profile; the width series are typical stock widths from the cited "
    "catalogues, not a single standard. MXL/XL/L widths are inches (1/8 in = 0.125 in).",
    "Profiles with the same pitch are not interchangeable (T5, AT5 and HTD 5M all have a 5 mm "
    "pitch but different teeth). T5/T10/AT5 widths are open-end belting widths.",
    "Cross-check: Texas Belting's master chart gives the same pitches (MXL 2.032 mm, XL 5.080 "
    "mm, L 9.525 mm, T5/AT5 5 mm, T10 10 mm, 3M/5M/8M).",
]


# --- V-belts -------------------------------------------------------------------------------

# section: (top width, height, recommended minimum pulley pitch diameter), mm.
_VBELTS: dict[str, tuple[float, float, float]] = {
    "Z": (10, 6, 50),
    "A": (13, 8, 71),
    "B": (17, 11, 125),
    "C": (22, 14, 200),
    "SPZ": (9.7, 8, 63),
    "SPA": (12.7, 10, 90),
    "SPB": (17, 13, 140),
    "SPC": (22, 18, 224),
}
_VBELT_DISAGREE = {
    "A": "Wikipedia 'Belt (mechanical)' gives height 9 mm",
    "SPZ": "Wikipedia 'Belt (mechanical)' gives top width 10 mm",
    "SPB": "Wikipedia 'Belt (mechanical)' gives height 12 mm",
}


def _vbelt_rows() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for key, (top, height, dmin) in _VBELTS.items():
        classical = not key.startswith("SP")
        table = (
            "section 'Standard v-belt', 'Table 1: Standard v-belt dimensions'"
            if classical
            else "section 'Wedge v-belts', 'Table 2: Wedge v-belt dimensions'"
        )
        tag = f"ISO 4184 {key} section"
        info = {"section": f"{key} ({'classical' if classical else 'narrow (wedge)'} V-belt)"}
        if key in _VBELT_DISAGREE:
            info["cross-check"] = _VBELT_DISAGREE[key]
        else:
            info["cross-check"] = "Wikipedia 'Belt (mechanical)' agrees"
        rows[key] = {
            "values": {
                "topWidth": (top, "mm", f"{tag} top width"),
                "height": (height, "mm", f"{tag} height"),
                "minimumPitchDiameter": (
                    dmin,
                    "mm",
                    f"{tag} recommended minimum pulley pitch diameter",
                ),
            },
            "info": info,
            "sources": [
                _cite("tameson-v-belt", table),
                _cite("wikipedia-belt", "section 'V-belt profiles', metric profile table"),
            ],
        }
    return rows


_VBELT_NOTES = [
    "Section dimensions as printed by Tameson (Tables 1 and 2), cross-checked against the "
    "Wikipedia profile table; disagreements are noted per row.",
    "The pulley groove angle is not tabulated: it depends on the datum diameter (ISO 4183, not "
    "openly available). Take it from the pulley drawing or catalogue, or mark it assumed.",
]


# --- bolt property classes ------------------------------------------------------------------

# ISO 898-1:2013 Table 3, MPa: (Rm nom, Rm min, yield nom, yield min, yield symbol, Sp nom).
# 8.8 has a row for d <= 16 mm and one for d > 16 mm; 9.8 is specified for d <= 16 mm only.
_BOLTS: dict[str, tuple[int, int, int, int, str, int]] = {
    "4.6": (400, 400, 240, 240, "ReL", 225),
    "4.8": (400, 420, 320, 340, "Rpf", 310),
    "5.6": (500, 500, 300, 300, "ReL", 280),
    "5.8": (500, 520, 400, 420, "Rpf", 380),
    "6.8": (600, 600, 480, 480, "Rpf", 440),
    "8.8 d<=16": (800, 800, 640, 640, "Rp0.2", 580),
    "8.8 d>16": (800, 830, 640, 660, "Rp0.2", 600),
    "9.8 d<=16": (900, 900, 720, 720, "Rp0.2", 650),
    "10.9": (1000, 1040, 900, 940, "Rp0.2", 830),
    "12.9": (1200, 1220, 1080, 1100, "Rp0.2", 970),
}
_BOLT_YIELD = {
    "ReL": "lower yield strength ReL",
    "Rp0.2": "stress at 0.2 % non-proportional elongation Rp0.2",
    "Rpf": "stress at 0.0048d non-proportional elongation Rpf (full-size fastener)",
}
_BOLT_TABLE = "Table 3 'Mechanical and physical properties of bolts, screws and studs', Nos. 1-5 (printed p. 8, PDF p. 12)"


def _bolt_rows() -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    for key, (rm_nom, rm_min, y_nom, y_min, symbol, sp) in _BOLTS.items():
        cls, _, size = key.partition(" ")
        size_text = {"d<=16": ", d ≤ 16 mm", "d>16": ", d > 16 mm"}.get(size, "")
        tag = f"ISO 898-1 class {cls}{size_text}"
        info = {
            "property class": f"{cls}{size_text}",
            "yield strength": _BOLT_YIELD[symbol],
            "proof strength ratio": f"{sp / y_min:.2f} (Sp,nom / {symbol},min)",
        }
        if symbol == "Rpf":
            info["note"] = (
                "Rpf,min for 4.8, 5.8 and 6.8 is given for the proof stress ratio only and is "
                "not a test value (Table 3, footnote e)"
            )
        if key == "9.8 d<=16":
            info["note"] = "class 9.8 is specified for d ≤ 16 mm only"
        rows[key] = {
            "values": {
                "tensileStrengthNominal": (rm_nom, "MPa", f"{tag}, Rm,nom"),
                "tensileStrength": (rm_min, "MPa", f"{tag}, Rm,min"),
                "yieldStrengthNominal": (y_nom, "MPa", f"{tag}, {symbol},nom"),
                "yieldStrength": (y_min, "MPa", f"{tag}, {symbol},min"),
                "proofStrength": (sp, "MPa", f"{tag}, proof stress Sp,nom"),
            },
            "info": info,
            "use_with": {"joint.preloaded-tension-joint.v1": ["proofStrength"]},
            "sources": [_cite("iteh-iso898-1", _BOLT_TABLE)],
        }
    return rows


_BOLT_NOTES = [
    "Values are the ISO 898-1:2013 Table 3 values for carbon and alloy steel bolts, screws and "
    "studs at room temperature. The nominal values only fix the class designation (Rm,nom/100 "
    "before the dot, 10 × yield/tensile ratio after it); design with the minimum values and "
    "the proof stress.",
    "Class 8.8 has different minimums for d ≤ 16 mm and d > 16 mm. A key without a size, such as "
    "'8.8', returns the d ≤ 16 mm row, whose values are the lower of the two; give the size "
    "('8.8 M20') for the d > 16 mm row. Class 9.8 is specified for d ≤ 16 mm only.",
    "yieldStrength is ReL,min for 4.6 and 5.6, Rp0.2,min for 8.8 to 12.9 and Rpf,min (full-size "
    "fastener) for 4.8, 5.8 and 6.8.",
]


# --- registry ------------------------------------------------------------------------------

TABLES: dict[str, dict[str, Any]] = {
    "metric-thread": {
        "title": "ISO metric threads, coarse and fine pitch, M1.6–M64",
        "standards": "ISO 261 / ISO 262 / ISO 68-1 (basic profile)",
        "key_format": "'M10' (coarse pitch) or 'M10x1.25' (fine pitch)",
        "rows": _thread_rows(),
        "notes": _THREAD_NOTES,
    },
    "parallel-key": {
        "title": "Parallel keys and keyways by shaft diameter",
        "standards": "DIN 6885-1 (1968 edition); ISO 773 and KS B 1311 were not checked",
        "key_format": "shaft diameter '30 mm' or key size '8x7' (b x h)",
        "rows": _key_rows(),
        "notes": _KEY_NOTES,
    },
    "roller-chain": {
        "title": "Roller chains, simplex: ISO 606 B series and ANSI B29.1",
        "standards": "ISO 606 / DIN 8187 (B series); ASME/ANSI B29.1-2011",
        "key_format": "'08B' (ISO B series) or '40' (ANSI chain number)",
        "rows": _chain_rows(),
        "notes": _CHAIN_NOTES,
    },
    "timing-belt": {
        "title": "Timing belt profiles: pitch and typical widths",
        "standards": "profile designations as used by belt makers (Gates, Chiorino)",
        "key_format": "'MXL', 'XL', 'L', 'T5', 'T10', 'AT5', 'HTD 5M' (or '5M'), 'GT2'",
        "rows": _belt_rows(),
        "notes": _BELT_NOTES,
    },
    "v-belt": {
        "title": "Classical and narrow V-belt sections",
        "standards": "ISO 4184 (sections Z, A, B, C, SPZ, SPA, SPB, SPC)",
        "key_format": "'Z', 'A', 'B', 'C', 'SPZ', 'SPA', 'SPB', 'SPC'",
        "rows": _vbelt_rows(),
        "notes": _VBELT_NOTES,
    },
    "bolt-property-class": {
        "title": "Steel bolt property classes: tensile, yield and proof stress",
        "standards": "ISO 898-1:2013 (classes 4.6 to 12.9)",
        "key_format": "'8.8', '8.8 M20' (d > 16 mm row), '10.9', '12.9'",
        "rows": _bolt_rows(),
        "notes": _BOLT_NOTES,
    },
}

_TABLE_ALIASES = {
    "thread": "metric-thread",
    "threads": "metric-thread",
    "metric-threads": "metric-thread",
    "iso-thread": "metric-thread",
    "나사": "metric-thread",
    "key": "parallel-key",
    "keys": "parallel-key",
    "parallel-keys": "parallel-key",
    "키": "parallel-key",
    "chain": "roller-chain",
    "chains": "roller-chain",
    "roller-chains": "roller-chain",
    "체인": "roller-chain",
    "timing-belts": "timing-belt",
    "synchronous-belt": "timing-belt",
    "타이밍벨트": "timing-belt",
    "v-belts": "v-belt",
    "vbelt": "v-belt",
    "v벨트": "v-belt",
    "bolt": "bolt-property-class",
    "bolts": "bolt-property-class",
    "bolt-class": "bolt-property-class",
    "property-class": "bolt-property-class",
    "bolt-grade": "bolt-property-class",
    "iso-898-1": "bolt-property-class",
    "iso898-1": "bolt-property-class",
    "강도구분": "bolt-property-class",
    "볼트": "bolt-property-class",
    "볼트-강도": "bolt-property-class",
}


# --- key parsing ---------------------------------------------------------------------------

_THREAD_KEY = re.compile(r"^M\s*(\d+(?:\.\d+)?)\s*(?:[x×X*]\s*(\d+(?:\.\d+)?))?$", re.IGNORECASE)
_LENGTH = re.compile(r"^(?:Ø|ø|⌀|d\s*=?|shaft\s*)?\s*(\d+(?:\.\d+)?)\s*(mm|in|cm|m)?$", re.I)
_TO_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4}
_KEY_SIZE = re.compile(r"^(\d+)\s*[x×X*]\s*(\d+)$")


def _thread_key(key: str) -> str | None:
    match = _THREAD_KEY.match(key.strip())
    if not match:
        return None
    d = float(match.group(1))
    if match.group(2) is None or (d in _THREADS and float(match.group(2)) == _THREADS[d][1]):
        return f"M{_num(d)}"
    return f"M{_num(d)}x{_num(float(match.group(2)))}"


def _parallel_key(key: str, rows: dict[str, dict[str, Any]]) -> tuple[str | None, str | None]:
    """(row key, how it matched) for a key size '8x7' or a shaft diameter '30 mm'."""
    text = key.strip()
    size = _KEY_SIZE.match(text)
    if size:
        return f"{size.group(1)}x{size.group(2)}", None
    match = _LENGTH.match(text)
    if not match:
        return None, None
    d = float(match.group(1)) * _TO_MM[(match.group(2) or "mm").lower()]
    for row_key, row in rows.items():
        over, upto = row["range_mm"]
        if (over < d or (over == _KEYS[0][0] and d == over)) and d <= upto:
            return row_key, f"shaft diameter {_num(round(d, 4))} mm"
    raise StandardLookupError(
        f"No parallel key for a {_num(round(d, 4))} mm shaft: the table covers shafts from "
        f"{_num(_KEYS[0][0])} mm up to {_num(_KEYS[-1][1])} mm."
    )


def _chain_key(key: str) -> str:
    text = re.sub(r"[\s#]", "", key.upper())
    text = re.sub(r"^(ISO|ANSI|DIN|BS|RS|NO\.?)", "", text)
    text = re.sub(r"-1$", "", text)
    match = re.match(r"^(\d{1,2})B$", text)
    if match:
        return f"{int(match.group(1)):02d}B"
    return text


def _belt_key(key: str) -> str:
    text = re.sub(r"[\s_-]", "", key.upper())
    htd = re.match(r"^(?:HTD)?(\d)M(?:HTD)?$", text)
    if htd:
        return f"HTD {htd.group(1)}M"
    if text in ("GT2", "2GT", "GT22MM", "GT2MM", "2MGT", "2MGT2"):
        return "GT2 2mm"
    return text


_BOLT_KEY = re.compile(
    r"^(?:(?:property\s*)?class\s*|강도\s*구분\s*)?(\d{1,2})\.(\d)"
    r"(?:\s*\(?\s*(?:(M)\s*(\d+(?:\.\d+)?)|d\s*(<=|≤|>)\s*16(?:\s*mm)?|(>)\s*M\s*16|(<=|≤)\s*M\s*16)\s*\)?)?$",
    re.IGNORECASE,
)


def _bolt_key(key: str) -> tuple[str | None, str | None]:
    """(row key, how it matched) for '8.8', '8.8 M20', '8.8 d>16', 'class 10.9'."""
    match = _BOLT_KEY.match(key.strip())
    if not match:
        return None, None
    cls = f"{int(match.group(1))}.{match.group(2)}"
    if match.group(3):
        over = float(match.group(4)) > 16
        size = f"M{_num(float(match.group(4)))}"
    elif match.group(5) or match.group(6) or match.group(7):
        over = (match.group(5) or match.group(6) or match.group(7)) == ">"
        size = None
    else:
        over, size = False, None
    if cls not in ("8.8", "9.8"):
        return cls, None
    if cls == "9.8" and over:
        raise StandardLookupError(
            "Property class 9.8 is specified for d ≤ 16 mm only (ISO 898-1 Table 3)."
        )
    row = f"{cls} d>16" if over else f"{cls} d<=16"
    if size:
        return row, f"{size}: {'d > 16 mm' if over else 'd ≤ 16 mm'}"
    if cls == "8.8" and not (match.group(5) or match.group(6) or match.group(7)):
        return (
            row,
            "no size given: the d ≤ 16 mm row (the lower values); give '8.8 M20' for d > 16 mm",
        )
    return row, None


def _canonical(table: str, key: str) -> tuple[str | None, str | None]:
    rows = TABLES[table]["rows"]
    if table == "metric-thread":
        return _thread_key(key), None
    if table == "parallel-key":
        return _parallel_key(key, rows)
    if table == "roller-chain":
        return _chain_key(key), None
    if table == "timing-belt":
        return _belt_key(key), None
    if table == "bolt-property-class":
        return _bolt_key(key)
    return re.sub(r"\s", "", key.upper()), None


def resolve_table(name: str) -> str:
    text = re.sub(r"[\s_]+", "-", name.strip().lower())
    text = _TABLE_ALIASES.get(text, text)
    if text not in TABLES:
        raise StandardLookupError(
            f"No table {name!r}. Tables: {', '.join(TABLES)}. Call lookup_standard() without "
            "arguments to list them with their keys."
        )
    return text


# --- output --------------------------------------------------------------------------------


def input_text(value: float, unit: str, label: str) -> str:
    """The string ``calculate`` accepts: '1.5 mm (standard: ISO 261/262 coarse pitch, M10)'."""
    return f"{_num(value)} {unit} (standard: {label})"


def _row_out(table: str, key: str, row: dict[str, Any], matched: str | None) -> dict[str, Any]:
    values = {name: input_text(*spec) for name, spec in row["values"].items()}
    out: dict[str, Any] = {"table": table, "key": key}
    if matched:
        out["matched"] = matched
    out["values"] = values
    out["info"] = row.get("info") or {}
    if row.get("use_with"):
        out["use_with"] = {
            formula: {name: values[name] for name in names if name in values}
            for formula, names in row["use_with"].items()
        }
    out["sources"] = row["sources"]
    return out


def list_tables() -> dict[str, Any]:
    return {
        "tables": {
            name: {
                "title": t["title"],
                "standards": t["standards"],
                "key_format": t["key_format"],
                "keys": list(t["rows"]),
            }
            for name, t in TABLES.items()
        },
        "how_to_use": (
            "lookup_standard(table, key) returns one row. Paste its values into calculate as "
            "they are: the '(standard: ...)' note marks them as read from a standard table."
        ),
    }


def table_out(table: str) -> dict[str, Any]:
    t = TABLES[table]
    return {
        "table": table,
        "title": t["title"],
        "standards": t["standards"],
        "key_format": t["key_format"],
        "rows": {
            key: {
                "values": {name: f"{_num(v)} {u}" for name, (v, u, _l) in row["values"].items()},
                **({"info": row["info"]} if row.get("info") else {}),
            }
            for key, row in t["rows"].items()
        },
        "notes": t["notes"],
        "sources": sorted({s for row in t["rows"].values() for s in row["sources"]}),
    }


def lookup(table: str, key: str) -> dict[str, Any]:
    """One row of ``table`` as input-ready strings; StandardLookupError when it is not there."""
    table = resolve_table(table)
    rows = TABLES[table]["rows"]
    canonical, matched = _canonical(table, key)
    if canonical is None or canonical not in rows:
        hint = ""
        if table == "metric-thread" and canonical:
            d = canonical.lstrip("M").split("x")[0]
            sizes = [k for k in rows if k == f"M{d}" or k.startswith(f"M{d}x")]
            hint = (
                f" Pitches listed for M{d}: {', '.join(sizes)}."
                if sizes
                else " The table has the ISO 262 selected sizes M1.6–M64."
            )
        raise StandardLookupError(
            f"No row {key!r} in {table}. Write the key like {TABLES[table]['key_format']}."
            + hint
            + (f" Keys: {', '.join(rows)}." if len(rows) <= 30 else "")
        )
    out = _row_out(table, canonical, rows[canonical], matched)
    out["notes"] = TABLES[table]["notes"]
    return out


def find(key: str) -> dict[str, Any]:
    """A key without a table: the one table that has it. A property-class designation such as
    '8.8' or '10.9' goes to the bolt table rather than being read as a shaft diameter."""
    if _BOLT_KEY.match(key.strip()):
        return lookup("bolt-property-class", key)
    hits = []
    for table in TABLES:
        try:
            hits.append(lookup(table, key))
        except StandardLookupError:
            continue
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise StandardLookupError(
            f"No table has a row {key!r}. Give the table as well; key formats: "
            + "; ".join(f"{name}: {t['key_format']}" for name, t in TABLES.items())
            + "."
        )
    raise StandardLookupError(
        f"{key!r} is in several tables ({', '.join(h['table'] for h in hits)}); give the table."
    )


def lookup_standard(table: str | None = None, key: str | None = None) -> dict[str, Any]:
    """The MCP tool body: list tables, return one table, or return one row."""
    try:
        if not table and not key:
            return list_tables()
        if not key:
            try:
                name = resolve_table(table or "")
            except StandardLookupError:
                # A row key given in place of a table, e.g. lookup_standard("8.8").
                try:
                    return find(table or "")
                except StandardLookupError:
                    pass
                raise
            return table_out(name)
        if not table:
            return find(key)
        return lookup(table, key)
    except StandardLookupError as exc:
        return {"status": "error", "code": "not_found", "message": str(exc)}
