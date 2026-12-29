"""Generate and save Left 4 Dead 2 autoexec.cfg with automatic backup."""

from dataclasses import asdict
import json
import os
import shutil
from typing import Optional

from l4d2_commands import (
    AutoexecConfig,
    GLOW_DEFINITIONS,
    hex_to_rgb255,
    hex_to_source_rgb,
)


def generate_autoexec_text(cfg: AutoexecConfig) -> str:
    """Render AutoexecConfig into a clean, commented L4D2 autoexec.cfg string."""
    lines = [
        "// ==========================================",
        "// Left 4 Dead 2 - autoexec.cfg",
        "// Generado con L4D2 Autoexec Visual Config",
        "// ==========================================",
        "",
        "// --- GLOWS / CONTORNOS ---",
    ]

    for prefix, label, default_hex in GLOW_DEFINITIONS:
        hex_col = cfg.glows.get(prefix, default_hex)
        r, g, b = hex_to_source_rgb(hex_col)
        lines.append(f"// {label} ({hex_col})")
        lines.append(f'{prefix}_r "{r}"')
        lines.append(f'{prefix}_g "{g}"')
        lines.append(f'{prefix}_b "{b}"')

    lines.extend(
        [
            "",
            "// --- RED / RATES ---",
            f'cl_cmdrate "{cfg.cl_cmdrate}"',
            f'cl_updaterate "{cfg.cl_updaterate}"',
            f'cl_interp "{cfg.cl_interp}"',
            f'cl_interp_ratio "{cfg.cl_interp_ratio}"',
            f'rate "{cfg.rate}"',
            "",
            "// --- CAMARA, HUD Y MIRA NATIVA ---",
            f'cl_viewmodelfovsurvivor "{cfg.cl_viewmodelfovsurvivor}"',
            f'mat_monitorgamma "{cfg.mat_monitorgamma}"',
            f'net_graph "{cfg.net_graph}"',
        ]
    )

    cr, cg, cb = hex_to_rgb255(cfg.crosshair_color)
    lines.extend(
        [
            f'cl_crosshair_red "{cr}"',
            f'cl_crosshair_green "{cg}"',
            f'cl_crosshair_blue "{cb}"',
            f'cl_crosshair_alpha "{cfg.cl_crosshair_alpha}"',
            f'cl_crosshair_thickness "{cfg.cl_crosshair_thickness}"',
            f'cl_crosshair_dynamic "{cfg.cl_crosshair_dynamic}"',
            "",
            "// --- BINDS RAPIDOS ---",
        ]
    )

    for b in cfg.binds:
        key = b.get("key", "").strip()
        cmd = b.get("command", "").strip()
        if key and cmd:
            lines.append(f'bind "{key}" "{cmd}"')

    lines.extend(["", "echo \"[autoexec.cfg] Configuracion cargada correctamente.\"", ""])
    return "\n".join(lines)


def save_autoexec_file(cfg_dir: str, cfg: AutoexecConfig) -> Optional[str]:
    """Write autoexec.cfg to cfg_dir, creating autoexec.cfg.bak if one exists.

    Returns the backup path if a backup was created, else None.
    """
    if not os.path.isdir(cfg_dir):
        raise FileNotFoundError(f"La carpeta no existe: {cfg_dir}")

    target_path = os.path.join(cfg_dir, "autoexec.cfg")
    backup_path: Optional[str] = None

    if os.path.isfile(target_path):
        backup_path = os.path.join(cfg_dir, "autoexec.cfg.bak")
        shutil.copy2(target_path, backup_path)

    content = generate_autoexec_text(cfg)
    with open(target_path, "w", encoding="utf-8") as f:
        f.write(content)

    return backup_path


def export_profile_json(path: str, cfg: AutoexecConfig) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(asdict(cfg), f, indent=2, ensure_ascii=False)


def import_profile_json(path: str) -> AutoexecConfig:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return AutoexecConfig(**data)
