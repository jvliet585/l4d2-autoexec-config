"""Catalog of Left 4 Dead 2 console variables (cvars), defaults, and presets."""

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


def hex_to_source_rgb(hex_color: str) -> Tuple[float, float, float]:
    """Convert #RRGGBB to Source engine 0.0-1.0 RGB tuple."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        return (1.0, 1.0, 1.0)
    r = int(cleaned[0:2], 16) / 255.0
    g = int(cleaned[2:4], 16) / 255.0
    b = int(cleaned[4:6], 16) / 255.0
    return (round(r, 3), round(g, 3), round(b, 3))


def hex_to_rgb255(hex_color: str) -> Tuple[int, int, int]:
    """Convert #RRGGBB to 0-255 RGB tuple."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        return (255, 255, 255)
    return (int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16))


# (cvar_prefix, label_es, default_hex)
GLOW_DEFINITIONS: List[Tuple[str, str, str]] = [
    ("cl_glow_survivor", "Superviviente sano", "#4D66FF"),
    ("cl_glow_survivor_hurt", "Superviviente herido / incap.", "#FF6600"),
    ("cl_glow_survivor_vomit", "Superviviente con bilis", "#C912B8"),
    ("cl_glow_item", "Ítem cercano", "#B3B3FF"),
    ("cl_glow_item_far", "Ítem lejano", "#4D66FF"),
    ("cl_glow_infected", "Infectado aliado (Versus)", "#4D66FF"),
    ("cl_glow_ghost_infected", "Infectado fantasma (Versus)", "#FFFFFF"),
    ("cl_glow_ability", "Superviviente atrapado / Tank", "#FF0000"),
]

NETWORK_PRESETS: Dict[str, Dict[str, float]] = {
    "Oficial Valve (30 tick)": {
        "cl_cmdrate": 30,
        "cl_updaterate": 30,
        "cl_interp": 0.067,
        "cl_interp_ratio": 1,
        "rate": 30000,
    },
    "Competitivo / 60 tick": {
        "cl_cmdrate": 60,
        "cl_updaterate": 60,
        "cl_interp": 0.0167,
        "cl_interp_ratio": 1,
        "rate": 60000,
    },
    "Competitivo / 100 tick": {
        "cl_cmdrate": 100,
        "cl_updaterate": 100,
        "cl_interp": 0.0,
        "cl_interp_ratio": 1,
        "rate": 100000,
    },
}

DEFAULT_BINDS: List[Dict[str, str]] = [
    {"key": "F1", "command": "say_team Tank!", "desc": "Avisar Tank al equipo"},
    {"key": "F2", "command": "say_team Witch!", "desc": "Avisar Witch al equipo"},
    {"key": "F3", "command": "vocalize PlayerWarnTank", "desc": "Voz de alerta Tank"},
    {"key": "F10", "command": "retry", "desc": "Reconectar al servidor"},
]


@dataclass
class AutoexecConfig:
    """Full user configuration for L4D2 autoexec.cfg."""

    glows: Dict[str, str] = field(
        default_factory=lambda: {prefix: color for prefix, _, color in GLOW_DEFINITIONS}
    )

    # Network
    cl_cmdrate: int = 30
    cl_updaterate: int = 30
    cl_interp: float = 0.067
    cl_interp_ratio: int = 1
    rate: int = 30000

    # Camera, HUD & Native Crosshair
    cl_viewmodelfovsurvivor: int = 51
    mat_monitorgamma: float = 2.0
    net_graph: int = 0

    crosshair_color: str = "#8AE69A"
    cl_crosshair_alpha: int = 220
    cl_crosshair_thickness: int = 2
    cl_crosshair_dynamic: int = 1

    # Binds
    binds: List[Dict[str, str]] = field(
        default_factory=lambda: [dict(b) for b in DEFAULT_BINDS]
    )
