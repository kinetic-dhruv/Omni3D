"""v8 Fast-Paced, Relentless 4-Second (120f @ 30fps) Floor-Anchored Sword Duel built via blender-vfx-mcp.

Fixes every visual & pacing issue diagnosed on the v7 contact sheet:
  1. Relentless 4.0s combat pacing: 4 distinct asymmetric clashes (High-Mid -> Low Parry -> High Overhead -> Forward Drive)
     with ZERO wide ping-pong resets, into Guard Break -> 6-frame Fencing Lunge Chest Pierce -> Snap Extraction -> Physics Drop!
  2. Snappy 3-4 frame razor clash bursts (zero lingering spider-web lightning, zero black center hole, zero milky snowball).
  3. Subtle grounded footstep grit & skid sparks (zero bright glowing hula-hoop rings under feet).
  4. True continuous-range anti-clip verification (`frame_start..frame_end`) so blades NEVER clip through bodies on approach frames.
  5. Sleek sideways fencing lunge silhouette (`rz` shoulder turn, straight braced back leg, swept off-hand counterbalance).
  6. Dynamic orbiting 3D anime camera (3/4 dash -> low clash -> OTS overhead -> diagonal stab punch-in -> low wide victory).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore

from blender_addon import build_command_registry
from blender_addon.handlers.common import get_object, link_to_collection


def _krot(obj_name: str, rx: float, ry: float, rz: float, frame: int) -> None:
    obj = get_object(obj_name)
    obj.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


def _kloc(obj_name: str, x: float, y: float, z: float, frame: int) -> None:
    obj = get_object(obj_name)
    obj.location = (x, y, z)
    obj.keyframe_insert(data_path="location", frame=frame)


def _keyframe_material_emission(mat_name: str, keyframes: list[tuple[int, float]]) -> None:
    mat = bpy.data.materials.get(mat_name)
    if not mat or not mat.use_nodes:
        return
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not bsdf or "Emission Strength" not in bsdf.inputs:
        return
    inp = bsdf.inputs["Emission Strength"]
    for f, val in keyframes:
        inp.default_value = float(val)
        inp.keyframe_insert(data_path="default_value", frame=int(f))


def pose_r15(
    p: dict,
    frame: int,
    x: float,
    y: float = 0.0,
    pelvis_rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    lower_rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    torso_rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    head_rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    ar: tuple[float, float, float] = (0.0, 0.0, 0.0),
    fr: tuple[float, float, float] = (28.0, 0.0, 0.0),
    al: tuple[float, float, float] = (0.0, 0.0, 0.0),
    fl: tuple[float, float, float] = (42.0, 0.0, 0.0),
    lr: tuple[float, float, float] = (0.0, 0.0, 0.0),
    sr: tuple[float, float, float] = (-22.0, 0.0, 0.0),
    ll: tuple[float, float, float] = (0.0, 0.0, 0.0),
    sl: tuple[float, float, float] = (-22.0, 0.0, 0.0),
    sword: tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> None:
    _kloc(p["root"], x, y, 0.0, frame)
    _kloc(p["pelvis"], 0.0, 0.0, 0.96, frame)
    _krot(p["pelvis"], *pelvis_rot, frame)
    _krot(p["lower_torso"], *lower_rot, frame)
    _krot(p["torso"], *torso_rot, frame)
    _krot(p["head"], *head_rot, frame)
    _krot(p["arm_r"], *ar, frame)
    _krot(p["forearm_r"], *fr, frame)
    _krot(p["arm_l"], *al, frame)
    _krot(p["forearm_l"], *fl, frame)
    _krot(p["leg_r"], *lr, frame)
    _krot(p["shin_r"], *sr, frame)
    _krot(p["leg_l"], *ll, frame)
    _krot(p["shin_l"], *sl, frame)
    _krot(p["sword"], *sword, frame)


def animate_fast_r15_duel(gp: dict, rp: dict, registry: dict) -> None:
    """Blazing 120-frame (4.0s) asymmetric sword combat with 4 varied clashes, guard break, & fencing pierce."""

    # ============== BEAT 1: COILED CROUCH -> EXPLOSIVE BLINK-DASH -> CLASH 1 (f1 -> f16..f19) ==============
    pose_r15(
        gp, 1, x=-2.70,
        pelvis_rot=(-14, -4, -20), lower_rot=(-6, 0, -10), torso_rot=(-10, 6, -14),
        head_rot=(20, -4, 38),
        ar=(-14, -14, -38), fr=(58, 0, 12), al=(36, 0, 24), fl=(68, 0, 18),
        lr=(-26, 0, 0), sr=(-28, 0, 0), ll=(36, 0, 0), sl=(-36, 0, 0),
        sword=(-28, 0, -10),
    )
    pose_r15(
        rp, 1, x=2.70,
        pelvis_rot=(-6, 5, 16), lower_rot=(-4, 0, -10), torso_rot=(-8, -6, -16),
        head_rot=(12, 4, 14),
        ar=(82, 10, -24), fr=(56, 0, -8), al=(22, 0, 18), fl=(58, 0, 14),
        lr=(32, 0, 0), sr=(-32, 0, 0), ll=(-24, 0, 0), sl=(-24, 0, 0),
        sword=(-16, 0, -6),
    )

    # Explosive dash mid-stride (f7): blades drawn safely back outside shoulders!
    pose_r15(
        gp, 7, x=-1.92,
        pelvis_rot=(-20, 6, -16), lower_rot=(-8, 0, -10), torso_rot=(-12, 8, -18),
        head_rot=(26, -6, 36),
        ar=(18, -20, -46), fr=(64, 0, 8), al=(52, 0, 20), fl=(72, 0, 16),
        lr=(48, 0, 0), sr=(-52, 0, 0), ll=(-40, 0, 0), sl=(-28, 0, 0),
        sword=(-28, 0, -14),
    )
    pose_r15(
        rp, 7, x=1.92,
        pelvis_rot=(-16, -6, -10), lower_rot=(-6, 0, -10), torso_rot=(-10, -8, -18),
        head_rot=(22, 6, 30),
        ar=(96, 0, -28), fr=(56, 0, -8), al=(-24, 0, 26), fl=(60, 0, 12),
        lr=(-36, 0, 0), sr=(-32, 0, 0), ll=(46, 0, 0), sl=(-48, 0, 0),
        sword=(-18, 0, -10),
    )

    # Snappy outer swing windup (f12) right before Clash 1
    pose_r15(
        gp, 12, x=-1.52,
        pelvis_rot=(-14, -8, -22), lower_rot=(-6, 0, -12), torso_rot=(-8, 10, -20),
        head_rot=(18, -6, 44),
        ar=(74, 0, -34), fr=(60, 0, -6), al=(36, 0, 26), fl=(72, 0, 16),
        lr=(-30, 0, 0), sr=(-32, 0, 0), ll=(40, 0, 0), sl=(-42, 0, 0),
        sword=(-26, 0, -16),
    )
    pose_r15(
        rp, 12, x=1.52,
        pelvis_rot=(-14, 8, -18), lower_rot=(-6, 0, -10), torso_rot=(-8, -10, -20),
        head_rot=(18, 6, 40),
        ar=(96, 0, -30), fr=(56, 0, -8), al=(-26, 0, 28), fl=(64, 0, 14),
        lr=(40, 0, 0), sr=(-42, 0, 0), ll=(-30, 0, 0), sl=(-30, 0, 0),
        sword=(-20, 0, -14),
    )

    # CLASH 1 (f16 -> f19): Mid-high center X-clash!
    for f in (16, 19):
        pose_r15(
            gp, f, x=-1.26,
            pelvis_rot=(-10, 8, 8), lower_rot=(-4, 0, 6), torso_rot=(-6, -6, 6),
            head_rot=(14, 4, -18),
            ar=(38, -22, 16), fr=(30, 0, 4), al=(44, 0, 38), fl=(72, 0, 22),
            lr=(38, 0, 0), sr=(-38, 0, 0), ll=(-28, 0, 0), sl=(-20, 0, 0),
            sword=(-28, 0, 10),
        )
        pose_r15(
            rp, f, x=1.26,
            pelvis_rot=(-10, -8, 8), lower_rot=(-4, 0, 6), torso_rot=(-6, 6, 6),
            head_rot=(14, -4, -18),
            ar=(40, 22, 16), fr=(30, 0, 4), al=(40, 0, 36), fl=(68, 0, 20),
            lr=(36, 0, 0), sr=(-36, 0, 0), ll=(-30, 0, 0), sl=(-22, 0, 0),
            sword=(-28, 0, 10),
        )

    # ============== BEAT 2: ZERO-RESET CLOSE-QUARTERS LOW PARRY CLASH 2 (f20 -> f27..f29) ==============
    # Both stay right in range! Gray ducks low & coils blade back-down; Red winds a low-to-mid horizontal rip!
    pose_r15(
        gp, 23, x=-1.58,
        pelvis_rot=(-18, -10, -24), lower_rot=(-6, 0, -14), torso_rot=(-8, 10, -18),
        head_rot=(22, -6, 48),
        ar=(4, -22, -46), fr=(46, 0, 8), al=(42, 0, 28), fl=(72, 0, 18),
        lr=(-32, 0, 0), sr=(-42, 0, 0), ll=(44, 0, 0), sl=(-48, 0, 0),
        sword=(-38, 0, -22),
    )
    pose_r15(
        rp, 23, x=1.52,
        pelvis_rot=(-12, 8, -20), lower_rot=(-4, 0, -10), torso_rot=(-6, -10, -18),
        head_rot=(18, 6, 42),
        ar=(10, 26, -44), fr=(44, 0, 6), al=(-22, 0, 28), fl=(62, 0, 14),
        lr=(38, 0, 0), sr=(-44, 0, 0), ll=(-28, 0, 0), sl=(-32, 0, 0),
        sword=(-36, 0, -20),
    )

    # CLASH 2 (f27 -> f29): LOW DIAGONAL PARRY CLASH (shifted slightly left, low crouch!)
    for f in (27, 29):
        pose_r15(
            gp, f, x=-1.34,
            pelvis_rot=(-16, 8, 8), lower_rot=(-6, 0, 6), torso_rot=(-6, -8, 6),
            head_rot=(20, 4, -18),
            ar=(20, -24, 16), fr=(26, 0, 4), al=(36, 0, 34), fl=(68, 0, 18),
            lr=(42, 0, 0), sr=(-48, 0, 0), ll=(-32, 0, 0), sl=(-28, 0, 0),
            sword=(-26, 0, 10),
        )
        pose_r15(
            rp, f, x=1.18,
            pelvis_rot=(-14, -8, 8), lower_rot=(-6, 0, 6), torso_rot=(-6, 8, 6),
            head_rot=(18, -4, -18),
            ar=(22, 24, 16), fr=(26, 0, 4), al=(32, 0, 32), fl=(64, 0, 16),
            lr=(-32, 0, 0), sr=(-36, 0, 0), ll=(40, 0, 0), sl=(-44, 0, 0),
            sword=(-26, 0, 10),
        )

    # ============== BEAT 3: RED'S OVERHEAD CLEAVE -> HIGH CLASH 3 (f30 -> f38..f41) ==============
    pose_r15(
        rp, 34, x=1.50,
        pelvis_rot=(-12, 8, -16), lower_rot=(-6, 0, -10), torso_rot=(-8, -10, -18),
        head_rot=(18, 6, 36),
        ar=(104, 0, -22), fr=(54, 0, -8), al=(-24, 0, 26), fl=(62, 0, 14),
        lr=(42, 0, 0), sr=(-44, 0, 0), ll=(-32, 0, 0), sl=(-28, 0, 0),
        sword=(-18, 0, -8),
    )
    pose_r15(
        gp, 34, x=-1.52,
        pelvis_rot=(4, -6, 6), lower_rot=(2, 0, 4), torso_rot=(2, 6, 4),
        head_rot=(-4, -4, -10),
        ar=(58, -10, -12), fr=(46, 0, 8), al=(44, 0, 32), fl=(76, 0, 20),
        lr=(-26, 0, 0), sr=(-30, 0, 0), ll=(34, 0, 0), sl=(-38, 0, 0),
        sword=(-36, 0, -6),
    )

    # CLASH 3 (f38 -> f41): HIGH OVERHEAD BLOCK (blades crossed way above head level!)
    for f in (38, 41):
        pose_r15(
            gp, f, x=-1.24,
            pelvis_rot=(4, -8, 8), lower_rot=(2, 0, 4), torso_rot=(2, 6, 6),
            head_rot=(-6, -4, -14),
            ar=(60, -20, 16), fr=(26, 0, 4), al=(52, 0, 40), fl=(78, 0, 22),
            lr=(-30, 0, 0), sr=(-34, 0, 0), ll=(38, 0, 0), sl=(-40, 0, 0),
            sword=(-28, 0, 10),
        )
        pose_r15(
            rp, f, x=1.22,
            pelvis_rot=(-8, 8, 8), lower_rot=(-4, 0, 4), torso_rot=(-4, -6, 6),
            head_rot=(12, 4, -14),
            ar=(62, 20, 16), fr=(26, 0, 4), al=(32, 0, 32), fl=(64, 0, 18),
            lr=(40, 0, 0), sr=(-42, 0, 0), ll=(-30, 0, 0), sl=(-22, 0, 0),
            sword=(-28, 0, 10),
        )

    # ============== BEAT 4: GRAY DRIVES RED ACROSS CENTER LINE -> CLASH 4 (f42 -> f50..f53) ==============
    pose_r15(
        gp, 45, x=-1.40,
        pelvis_rot=(-10, -10, -24), lower_rot=(-4, 0, -14), torso_rot=(-6, 12, -20),
        head_rot=(14, -8, 48),
        ar=(18, -28, -48), fr=(50, 0, 8), al=(40, 0, 26), fl=(70, 0, 18),
        lr=(34, 0, 0), sr=(-38, 0, 0), ll=(-28, 0, 0), sl=(-30, 0, 0),
        sword=(-36, 0, -24),
    )
    pose_r15(
        rp, 45, x=1.84,
        pelvis_rot=(4, 4, -12), lower_rot=(2, 0, -6), torso_rot=(2, -4, -10),
        head_rot=(-4, 4, 24),
        ar=(88, 12, -26), fr=(46, 0, -6), al=(24, 0, 24), fl=(62, 0, 16),
        lr=(-22, 0, 0), sr=(-26, 0, 0), ll=(30, 0, 0), sl=(-34, 0, 0),
        sword=(-14, 0, -10),
    )

    # CLASH 4 (f50 -> f53): Gray pushes HARD +0.32m into Red's territory (`x=-0.92` vs `+1.56`, full 2.48m steel-on-steel!)
    for f in (50, 53):
        pose_r15(
            gp, f, x=-0.92,
            pelvis_rot=(-12, 8, 8), lower_rot=(-4, 0, 6), torso_rot=(-6, -8, 6),
            head_rot=(14, 6, -18),
            ar=(42, -22, 16), fr=(28, 0, 4), al=(36, 0, 34), fl=(68, 0, 18),
            lr=(44, 0, 0), sr=(-46, 0, 0), ll=(-34, 0, 0), sl=(-18, 0, 0),
            sword=(-28, 0, 10),
        )
        pose_r15(
            rp, f, x=1.56,
            pelvis_rot=(-8, -8, 8), lower_rot=(-4, 0, 6), torso_rot=(-4, 8, 6),
            head_rot=(10, -6, -18),
            ar=(44, 22, 16), fr=(28, 0, 4), al=(28, 0, 30), fl=(66, 0, 16),
            lr=(-34, 0, 0), sr=(-38, 0, 0), ll=(38, 0, 0), sl=(-42, 0, 0),
            sword=(-28, 0, 10),
        )

    # ============== BEAT 5: GUARD-BREAK DEFLECTION & COILED FENCING LUNGE PREP (f54 -> f66) ==============
    pose_r15(
        gp, 59, x=-1.18, y=0.20,
        pelvis_rot=(-8, -6, -14), lower_rot=(-4, 0, -8), torso_rot=(-4, 6, -10),
        head_rot=(12, -4, 28),
        ar=(20, -12, -38), fr=(50, 0, 8), al=(40, 0, 26), fl=(70, 0, 16),
        lr=(-26, 0, 0), sr=(-30, 0, 0), ll=(34, 0, 0), sl=(-36, 0, 0),
        sword=(-36, 0, -12),
    )
    pose_r15(
        rp, 59, x=1.96,
        pelvis_rot=(12, 10, -24), lower_rot=(6, 0, -12), torso_rot=(8, -10, -14),
        head_rot=(-12, 8, 42),
        ar=(6, -12, -56), fr=(18, 0, -8), al=(-22, 0, -28), fl=(48, 0, 10),
        lr=(-24, 0, 0), sr=(-28, 0, 0), ll=(30, 0, 0), sl=(-32, 0, 0),
        sword=(-52, 0, -18),
    )

    # Coiled fencing crouch (f66): Gray turns lead shoulder forward & cocks blade back clear of Red!
    pose_r15(
        gp, 66, x=-1.82, y=0.52,
        pelvis_rot=(-16, 2, 16), lower_rot=(-6, 0, 6), torso_rot=(-8, -4, 10),
        head_rot=(24, 2, -28),
        ar=(24, 0, -26), fr=(68, 0, 0), al=(-38, 0, 26), fl=(44, 0, 12),
        lr=(-36, 0, 0), sr=(-46, 0, 0), ll=(44, 0, 0), sl=(-50, 0, 0),
        sword=(-68, 0, -6),
    )
    pose_r15(
        rp, 66, x=1.68,
        pelvis_rot=(10, 8, -18), lower_rot=(4, 0, -10), torso_rot=(6, -8, -12),
        head_rot=(-10, 6, 32),
        ar=(4, -12, -62), fr=(16, 0, -8), al=(-18, 0, -24), fl=(44, 0, 10),
        lr=(-20, 0, 0), sr=(-24, 0, 0), ll=(26, 0, 0), sl=(-28, 0, 0),
        sword=(-56, 0, -18),
    )

    # ============== BEAT 6: 6-FRAME BLINK FENCING-LUNGE THROUGH-CHEST STAB (f72 -> f86) ==============
    # Sleek sideways fencing profile (lead shoulder forward +14/+10, rear leg extended straight, off-arm swept back!)
    pose_r15(
        gp, 72, x=-0.26, y=0.48,
        pelvis_rot=(-14, 4, 14), lower_rot=(-4, 0, 4), torso_rot=(-6, -4, 10),
        head_rot=(18, 2, -24),
        ar=(78, 0, -24), fr=(12, 0, 0), al=(-46, 0, 24), fl=(26, 0, 10),
        lr=(52, 0, 0), sr=(-52, 0, 0), ll=(-44, 0, 0), sl=(-8, 0, 0),
        sword=(-68, 0, -2),
    )
    pose_r15(
        rp, 72, x=1.44,
        pelvis_rot=(12, -4, 6), lower_rot=(6, 0, 2), torso_rot=(16, 4, 6),
        head_rot=(34, -4, -8),
        ar=(2, 0, -72), fr=(20, 0, -10), al=(14, 0, 68), fl=(34, 0, 10),
        lr=(-22, 0, 0), sr=(-30, 0, 0), ll=(22, 0, 0), sl=(-26, 0, 0),
        sword=(-60, 0, -20),
    )

    # Impaled shock hold (f86): Gray holds deep fencing lunge; Red sags onto buckling knees
    pose_r15(
        gp, 86, x=-0.26, y=0.48,
        pelvis_rot=(-14, 4, 14), lower_rot=(-4, 0, 4), torso_rot=(-6, -4, 10),
        head_rot=(18, 2, -24),
        ar=(78, 0, -24), fr=(12, 0, 0), al=(-46, 0, 24), fl=(26, 0, 10),
        lr=(52, 0, 0), sr=(-52, 0, 0), ll=(-44, 0, 0), sl=(-8, 0, 0),
        sword=(-68, 0, -2),
    )
    pose_r15(
        rp, 86, x=1.44,
        pelvis_rot=(16, -6, 6), lower_rot=(8, 0, 4), torso_rot=(20, 6, 4),
        head_rot=(38, -6, -8),
        ar=(-2, 0, -74), fr=(22, 0, -12), al=(8, 0, 72), fl=(42, 0, 12),
        lr=(28, 0, 0), sr=(-58, 0, 0), ll=(24, 0, 0), sl=(-48, 0, 0),
        sword=(-66, 0, -22),
    )

    # ============== BEAT 7: SNAP EXTRACTION (f90) -> PHYSICS WEAPON DROP (f91) -> BODY SLAM (f101) ==============
    pose_r15(
        gp, 90, x=-1.26, y=0.22,
        pelvis_rot=(-4, -4, -14), lower_rot=(-2, 0, -6), torso_rot=(-2, 4, -10),
        head_rot=(6, -2, 24),
        ar=(14, 0, -28), fr=(46, 0, 8), al=(-14, 0, 22), fl=(54, 0, 12),
        lr=(22, 0, 0), sr=(-24, 0, 0), ll=(-18, 0, 0), sl=(-20, 0, 0),
        sword=(-28, 0, 0),
    )
    pose_r15(
        rp, 90, x=1.50,
        pelvis_rot=(22, -6, 6), lower_rot=(8, 0, 4), torso_rot=(20, 6, 4),
        head_rot=(36, -6, -8),
        ar=(-6, 0, -70), fr=(22, 0, -10), al=(14, 0, 64), fl=(44, 0, 10),
        lr=(38, 0, 0), sr=(-72, 0, 0), ll=(30, 0, 0), sl=(-60, 0, 0),
        sword=(-74, 0, -20),
    )

    # Mid-fall (f95): Red's knees give out after sword detaches into real rigid-body gravity at f91!
    pose_r15(
        rp, 95, x=1.84,
        pelvis_rot=(54, -8, 8), lower_rot=(8, 0, 4), torso_rot=(12, 6, 4),
        head_rot=(20, -6, -8),
        ar=(-10, 0, -72), fr=(18, 0, -10), al=(18, 0, 56), fl=(46, 0, 10),
        lr=(44, 0, 0), sr=(-78, 0, 0), ll=(34, 0, 0), sl=(-66, 0, 0),
        sword=(-86, 0, -16),
    )

    # Heavy Floor Slam (f101)
    pose_r15(
        rp, 101, x=2.22,
        pelvis_rot=(88, -4, 12), lower_rot=(0, 0, 2), torso_rot=(2, 4, 2),
        head_rot=(14, -4, -6),
        ar=(-14, 0, -78), fr=(14, 0, -8), al=(12, 0, 54), fl=(32, 0, 8),
        lr=(26, 0, 0), sr=(-42, 0, 0), ll=(16, 0, 0), sl=(-28, 0, 0),
        sword=(-88, 0, -14),
    )

    # Victorious low flourish settle (f120)
    pose_r15(
        gp, 120, x=-1.32, y=0.16,
        pelvis_rot=(0, -3, -16), lower_rot=(0, 0, -6), torso_rot=(2, 3, -12),
        head_rot=(4, -2, 30),
        ar=(8, 0, -32), fr=(24, 0, 6), al=(-10, 0, 16), fl=(34, 0, 10),
        lr=(14, 0, 0), sr=(-14, 0, 0), ll=(-12, 0, 0), sl=(-12, 0, 0),
        sword=(-24, 0, 0),
    )
    pose_r15(
        rp, 120, x=2.28,
        pelvis_rot=(89, -2, 12), lower_rot=(0, 0, 2), torso_rot=(0, 2, 2),
        head_rot=(4, -2, -4),
        ar=(-12, 0, -80), fr=(10, 0, -6), al=(6, 0, 50), fl=(20, 0, 6),
        lr=(18, 0, 0), sr=(-28, 0, 0), ll=(10, 0, 0), sl=(-18, 0, 0),
        sword=(-88, 0, -12),
    )

    # 1. SNAPPY ROBLOX/ANIME EASING PROFILES
    joint_keys = ("root", "pelvis", "lower_torso", "torso", "head", "arm_r", "forearm_r", "arm_l", "forearm_l", "leg_r", "shin_r", "leg_l", "shin_l", "sword")
    all_parts = [gp[k] for k in joint_keys] + [rp[k] for k in joint_keys]
    registry["apply_combat_easing_profile"](
        {
            "object_names": all_parts,
            "beats": [
                {"frame": 1, "style": "windup"},
                {"frame": 7, "style": "strike"},
                {"frame": 12, "style": "strike"},
                {"frame": 16, "style": "hitstop"},
                {"frame": 19, "style": "recoil"},
                {"frame": 23, "style": "strike"},
                {"frame": 27, "style": "hitstop"},
                {"frame": 29, "style": "recoil"},
                {"frame": 34, "style": "strike"},
                {"frame": 38, "style": "hitstop"},
                {"frame": 41, "style": "recoil"},
                {"frame": 45, "style": "windup"},
                {"frame": 50, "style": "hitstop"},
                {"frame": 53, "style": "recoil"},
                {"frame": 59, "style": "anticipation"},
                {"frame": 66, "style": "strike"},
                {"frame": 72, "style": "hitstop"},
                {"frame": 86, "style": "recoil"},
                {"frame": 90, "style": "fall"},
                {"frame": 95, "style": "fall"},
                {"frame": 101, "style": "bounce"},
            ],
        }
    )

    # 2. KINEMATIC OVERLAPPING ACTION (hips lead -1f, elbows/head/wrist lag +1f; protect impacts & transitions!)
    protected = [1, 16, 19, 27, 29, 38, 41, 50, 53, 66, 72, 86, 90, 101, 120]
    overlap_offsets = {}
    for fp in (gp, rp):
        overlap_offsets.update(
            {
                fp["pelvis"]: -1,
                fp["lower_torso"]: -1,
                fp["head"]: 1,
                fp["forearm_r"]: 1,
                fp["forearm_l"]: 1,
                fp["shin_r"]: 1,
                fp["shin_l"]: 1,
                fp["sword"]: 1,
            }
        )
    ov_res = registry["apply_overlapping_action"]({"object_offsets": overlap_offsets, "protected_frames": protected})
    print("=== OVERLAPPING ACTION ===", json.dumps(ov_res))

    # 3. ORGANIC BREATHING + BLADE-LOCK TREMOR + IMPALED SHOCK SHUDDER
    life_res = registry["add_secondary_life_motion"](
        {
            "breathing": [
                {"object_name": gp["torso"], "axis": 0, "amplitude_deg": 2.4, "period_frames": 12.0, "frame_start": 1, "frame_end": 120},
                {"object_name": gp["forearm_l"], "axis": 0, "amplitude_deg": 3.2, "period_frames": 14.0, "frame_start": 1, "frame_end": 120},
                {"object_name": gp["head"], "axis": 0, "amplitude_deg": 1.8, "period_frames": 16.0, "frame_start": 1, "frame_end": 120},
                {"object_name": rp["torso"], "axis": 0, "amplitude_deg": 2.6, "period_frames": 11.0, "frame_start": 1, "frame_end": 71},
                {"object_name": rp["forearm_l"], "axis": 0, "amplitude_deg": 3.2, "period_frames": 13.0, "frame_start": 1, "frame_end": 71},
            ],
            "tremor_windows": [
                {"frame_start": 16, "frame_end": 19, "amplitude_deg": 2.4, "axes": [0, 1, 2], "object_names": [gp["torso"], gp["arm_r"], gp["sword"], rp["torso"], rp["arm_r"], rp["sword"]]},
                {"frame_start": 27, "frame_end": 29, "amplitude_deg": 2.2, "axes": [0, 1, 2], "object_names": [gp["torso"], gp["arm_r"], gp["sword"], rp["torso"], rp["arm_r"], rp["sword"]]},
                {"frame_start": 38, "frame_end": 41, "amplitude_deg": 2.4, "axes": [0, 1, 2], "object_names": [gp["torso"], gp["arm_r"], gp["sword"], rp["torso"], rp["arm_r"], rp["sword"]]},
                {"frame_start": 50, "frame_end": 53, "amplitude_deg": 2.6, "axes": [0, 1, 2], "object_names": [gp["torso"], gp["arm_r"], gp["sword"], rp["torso"], rp["arm_r"], rp["sword"]]},
                {"frame_start": 72, "frame_end": 86, "amplitude_deg": 3.2, "axes": [0, 1, 2], "object_names": [rp["torso"], rp["head"], rp["arm_r"], rp["arm_l"]]},
            ],
        }
    )
    print("=== SECONDARY LIFE & STRUGGLE TREMOR ===", json.dumps(life_res))


def main() -> None:
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    preview_only = "--preview-only" in args
    out_mp4 = next((a for a in args if not a.startswith("--")), str(ROOT / "dist" / "test_outputs" / "gray_vs_red_duel_v8.mp4"))
    Path(out_mp4).parent.mkdir(parents=True, exist_ok=True)

    registry = build_command_registry()

    registry["configure_scene"](
        {
            "clear_scene": True,
            "fps": 30,
            "frame_start": 1,
            "frame_end": 120,
            "render_engine": "EEVEE",
            "resolution_x": 854,
            "resolution_y": 480,
            "samples": 14,
            "motion_blur": True,
            "motion_blur_shutter": 0.40,
            "eevee_bloom": True,
            "bloom_threshold": 1.35,
            "bloom_intensity": 0.05,
            "eevee_ssr": True,
            "world_color": [0.018, 0.024, 0.040],
            "world_strength": 0.45,
        }
    )

    scene = bpy.context.scene
    if hasattr(scene, "eevee"):
        # Blender 4.2+ (EEVEE Next) removed some of these settings.
        for name, value in (
            ("use_soft_shadows", True),
            ("shadow_cube_size", "1024"),
            ("shadow_cascade_size", "1024"),
            ("use_gtao", True),
            ("gtao_distance", 0.45),
        ):
            if hasattr(scene.eevee, name):
                setattr(scene.eevee, name, value)

    # 1. GROUNDED TILED SLATE ARENA FLOOR
    registry["create_grounded_arena_floor"](
        {
            "name": "Arena_Floor",
            "size": 36.0,
            "floor_z": 0.0,
            "ring_radius": 4.6,
            "tile_scale": 18.0,
            "add_arena_ring": True,
            "ring_emission": 1.8,
        }
    )

    # 2. ARTICULATED R15 RIGS
    gray_rig = registry["create_block_combat_rig"](
        {
            "name": "GrayMan",
            "preset": "R15",
            "facing_deg": -90.0,
            "location": [-2.7, 0.0, 0.0],
            "body_color": [0.55, 0.58, 0.64, 1.0],
            "blade_length": 1.95,
            "blade_color": [0.80, 0.95, 1.0, 1.0],
            "blade_emission_color": [0.30, 0.78, 1.0, 1.0],
            "blade_emission_strength": 6.5,
        }
    )
    red_rig = registry["create_block_combat_rig"](
        {
            "name": "RedMan",
            "preset": "R15",
            "facing_deg": 90.0,
            "location": [2.7, 0.0, 0.0],
            "body_color": [0.22, 0.025, 0.025, 1.0],
            "blade_length": 1.95,
            "blade_color": [1.0, 0.15, 0.08, 1.0],
            "blade_emission_color": [1.0, 0.08, 0.03, 1.0],
            "blade_emission_strength": 10.0,
        }
    )

    gp, gs = gray_rig["parts"], gray_rig["sockets"]
    rp, rs = red_rig["parts"], red_rig["sockets"]

    registry["apply_vfx_shader"](
        {
            "object_name": rp["torso"],
            "object_names": rp["meshes"],
            "effect_type": "rim_aura",
            "material_name": "RedMan_RimAura_Mat",
            "base_color": [0.24, 0.02, 0.02],
            "color": [1.0, 0.08, 0.03],
            "rim_blend": 0.48,
            "emission_strength": 7.5,
            "intensity_keyframes": [
                {"frame": 1, "value": 7.5},
                {"frame": 71, "value": 8.5},
                {"frame": 72, "value": 14.5},
                {"frame": 86, "value": 4.5},
                {"frame": 96, "value": 1.4},
                {"frame": 112, "value": 0.25},
            ],
        }
    )

    _keyframe_material_emission(
        "RedMan_BladeMat",
        [(1, 10.0), (71, 10.0), (72, 14.0), (90, 4.2), (101, 1.0), (115, 0.35)],
    )

    # 3. ANIMATE FAST-PACED 120-FRAME DUEL
    animate_fast_r15_duel(gp, rp, registry)

    # 4. DYNAMIC ORBITING 3D ANIME COMBAT CAMERA (NO flat 2D side-scroller!)
    cam_res = registry["create_cinematic_camera"](
        {
            "name": "Duel_Cam",
            "preset": "static",
            "location": [-1.2, -6.2, 1.65],
            "target_location": [0.0, 0.0, 1.20],
            "focal_length": 34.0,
            "use_dof": False,
        }
    )
    cam_name = cam_res["camera_name"]
    tgt_name = cam_res["target_object"]
    for f, cloc, tloc in (
        (1, (-1.2, -6.3, 1.65), (0.0, 0.0, 1.18)),
        (16, (0.25, -5.2, 1.52), (0.0, 0.0, 1.32)),
        (27, (-1.45, -4.9, 1.28), (-0.05, 0.0, 1.08)),
        (38, (1.45, -5.0, 2.02), (0.0, 0.0, 1.52)),
        (50, (-0.55, -4.9, 1.56), (0.42, 0.0, 1.32)),
        (66, (-1.65, -4.7, 1.42), (0.15, 0.0, 1.26)),
        (72, (1.25, -4.35, 1.56), (0.68, 0.0, 1.30)),
        (86, (1.80, -4.15, 1.64), (0.78, 0.0, 1.28)),
        (101, (0.85, -5.35, 1.72), (0.62, 0.0, 0.86)),
        (120, (0.45, -5.75, 1.78), (0.52, 0.0, 0.78)),
    ):
        _kloc(cam_name, *cloc, f)
        _kloc(tgt_name, *tloc, f)

    # 5. FULL-TIMELINE FLOOR ANCHORING & BODY COLLISION SOLVER (1..120)
    coll_res = registry["solve_character_collisions"](
        {
            "characters": [
                {
                    "name": "GrayMan",
                    "root_object": gp["root"],
                    "torso_object": gp["torso"],
                    "mesh_names": gp["meshes"],
                    "foot_sockets": [gs["foot_R"], gs["foot_L"]],
                    "radius": 0.54,
                    "mass": 1.0,
                    "skid_color": [0.65, 0.88, 1.0],
                    "dust_color": [0.46, 0.56, 0.72],
                },
                {
                    "name": "RedMan",
                    "root_object": rp["root"],
                    "torso_object": rp["torso"],
                    "mesh_names": rp["meshes"],
                    "foot_sockets": [rs["foot_R"], rs["foot_L"]],
                    "radius": 0.54,
                    "mass": 1.0,
                    "skid_color": [1.0, 0.36, 0.14],
                    "dust_color": [0.76, 0.32, 0.24],
                },
            ],
            "floor_z": 0.0,
            "frame_start": 1,
            "frame_end": 120,
            "spawn_movement_fx": True,
            "skid_speed_threshold": 3.0,
            "ground_object": "Arena_Floor",
            "camera_name": cam_name,
        }
    )
    print("=== V8 FLOOR ANCHORING & COLLISION SOLVER ===")
    print(json.dumps(coll_res, indent=2))
    if not coll_res["audit_passed"]:
        raise RuntimeError(f"Full-timeline collision audit failed: {coll_res}")

    # 6. STRICT 5-IMPACT + CONTINUOUS RANGE ANTI-CLIP VERIFICATION (ZERO blade-through-body clips!)
    g_seg = [gs["blade_base"], gs["blade_tip"]]
    r_seg = [rs["blade_base"], rs["blade_tip"]]
    verify_res = registry["verify_choreography_contacts"](
        {
            "strict": True,
            "checks": [
                {"label": "Clash_1_MidHigh", "segment_a": g_seg, "segment_b": r_seg, "frame": 16, "max_distance": 0.26},
                {"label": "Clash_2_LowParry", "segment_a": g_seg, "segment_b": r_seg, "frame": 27, "max_distance": 0.26},
                {"label": "Clash_3_HighOverhead", "segment_a": g_seg, "segment_b": r_seg, "frame": 38, "max_distance": 0.26},
                {"label": "Clash_4_ForwardDrive", "segment_a": g_seg, "segment_b": r_seg, "frame": 50, "max_distance": 0.26},
                {"label": "Stab_Through_Chest", "segment_a": g_seg, "object_b": rs["chest"], "frame": 72, "max_distance": 0.26},
            ],
            "forbidden_clip_checks": [
                # Continuous range anti-clip across ALL pre-stab combat frames (1..66)!
                {"label": "AllPreStab_NoGrayBladeInRedHead", "segment_a": g_seg, "object_b": rs["head"], "frame_start": 1, "frame_end": 66, "step": 2, "min_distance": 0.42},
                {"label": "AllPreStab_NoGrayBladeInRedChest", "segment_a": g_seg, "object_b": rs["chest"], "frame_start": 1, "frame_end": 66, "step": 2, "min_distance": 0.42},
                {"label": "AllFight_NoRedBladeInGrayHead", "segment_a": r_seg, "object_b": gs["head"], "frame_start": 1, "frame_end": 90, "step": 2, "min_distance": 0.42},
                {"label": "AllFight_NoRedBladeInGrayChest", "segment_a": r_seg, "object_b": gs["chest"], "frame_start": 1, "frame_end": 90, "step": 2, "min_distance": 0.42},
                {"label": "Stagger_NoRedSelfHeadClip", "segment_a": r_seg, "object_b": rs["head"], "frame_start": 56, "frame_end": 90, "step": 2, "min_distance": 0.50},
                {"label": "Extract90_BladeClearOfChest", "segment_a": g_seg, "object_b": rs["chest"], "frame": 90, "min_distance": 0.40},
            ],
        }
    )
    print("=== V8 STRICT CONTINUOUS CONTACT & ANTI-CLIP VERIFICATION ===")
    print(json.dumps(verify_res, indent=2))

    # 7. REAL BULLET RIGID-BODY WEAPON DROP AT f91
    drop_res = registry["drop_weapon_with_physics"](
        {
            "name": "RedMan_DroppedSword_Phys",
            "weapon_pivot": rp["sword"],
            "weapon_meshes": rp["sword_meshes"],
            "drop_frame": 91,
            "ground_object": "Arena_Floor",
            "floor_z": 0.0,
            "release_velocity_offset": [-0.06, -0.07, 0.02],
            "spark_color": [1.0, 0.42, 0.14],
            "spawn_clang_sparks": True,
        }
    )
    print("=== REAL PHYSICS WEAPON DROP ===", json.dumps(drop_res))

    # 8. GROUNDED ARENA LIGHTING WITH EEVEE CONTACT SHADOWS
    def add_area_light(name, loc, rot_deg, energy, color, size=3.5, contact_shadow=True):
        ld = bpy.data.lights.new(name=f"{name}_Data", type="AREA")
        ld.energy = energy
        ld.color = color
        ld.size = size
        ld.use_shadow = True
        if contact_shadow and hasattr(ld, "use_contact_shadow"):
            ld.use_contact_shadow = True
            ld.contact_shadow_distance = 0.42
            ld.contact_shadow_thickness = 0.14
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(v) for v in rot_deg)
        link_to_collection(lo, "Lights")

    add_area_light("Arena_OverheadKey", (0.0, -1.2, 6.2), (10, 0, 0), 420.0, (0.86, 0.92, 1.0), size=2.6, contact_shadow=True)
    add_area_light("KeyLight_Cool", (-4.4, -4.6, 4.6), (52, 0, -34), 260.0, (0.82, 0.90, 1.0), size=3.2, contact_shadow=True)
    add_area_light("RimLight_Back", (0.0, 5.4, 3.8), (-56, 0, 180), 340.0, (0.72, 0.86, 1.0), size=4.6, contact_shadow=False)
    add_area_light("FillLight_Warm", (4.2, -4.2, 2.8), (66, 0, 38), 130.0, (1.0, 0.36, 0.28), size=3.2, contact_shadow=True)

    # 9. RAZOR-SNAPPY SLASH RIBBONS (forward-swing only!) + CRESCENT ARC
    for r_cfg in (
        {"name": "Gray_Ribbon_Clash1", "tip_target": gs["blade_tip"], "base_target": gs["blade_base"], "frame_start": 12, "frame_end": 16, "substeps": 4, "trail_length": 0.45, "fade_frames": 4, "inner_trim": 0.35, "core_color": [0.88, 0.98, 1.0], "edge_color": [0.10, 0.52, 1.0], "emission_strength": 9.5},
        {"name": "Red_Ribbon_Clash1", "tip_target": rs["blade_tip"], "base_target": rs["blade_base"], "frame_start": 12, "frame_end": 16, "substeps": 4, "trail_length": 0.45, "fade_frames": 4, "inner_trim": 0.35, "core_color": [1.0, 0.72, 0.62], "edge_color": [1.0, 0.06, 0.02], "emission_strength": 10.5},
        {"name": "Gray_Ribbon_Clash2", "tip_target": gs["blade_tip"], "base_target": gs["blade_base"], "frame_start": 23, "frame_end": 27, "substeps": 4, "trail_length": 0.42, "fade_frames": 4, "inner_trim": 0.35, "core_color": [0.88, 0.98, 1.0], "edge_color": [0.10, 0.52, 1.0], "emission_strength": 9.5},
        {"name": "Red_Ribbon_Clash3", "tip_target": rs["blade_tip"], "base_target": rs["blade_base"], "frame_start": 34, "frame_end": 38, "substeps": 4, "trail_length": 0.42, "fade_frames": 4, "inner_trim": 0.35, "core_color": [1.0, 0.72, 0.62], "edge_color": [1.0, 0.06, 0.02], "emission_strength": 10.5},
        {"name": "Gray_Ribbon_Clash4", "tip_target": gs["blade_tip"], "base_target": gs["blade_base"], "frame_start": 46, "frame_end": 50, "substeps": 4, "trail_length": 0.42, "fade_frames": 4, "inner_trim": 0.35, "core_color": [0.88, 0.98, 1.0], "edge_color": [0.10, 0.52, 1.0], "emission_strength": 9.5},
    ):
        registry["create_ribbon_trail"](r_cfg)

    registry["create_crescent_slash_vfx"](
        {
            "name": "Gray_Drive_Crescent",
            "shape": "crescent",
            "location": [0.15, 0.0, 1.44],
            "rotation_deg": [16.0, -10.0, -8.0],
            "frame_start": 48,
            "duration": 6,
            "radius": 1.75,
            "max_width": 0.46,
            "arc_degrees": 135.0,
            "sweep_degrees": 55.0,
            "core_color": [0.92, 0.99, 1.0],
            "edge_color": [0.12, 0.58, 1.0],
            "emission_strength": 11.0,
        }
    )

    # 10. 4 SNAPPY RAZOR CLASH BURSTS (3-5 frame duration -> ZERO lingering spiders or milky domes!) + STAB PIERCE
    for c_cfg in (
        {"name": "Clash1_VFX", "frame": 16, "scale": 0.95, "color": [1.0, 0.62, 0.10], "sparks": 180, "shake": 0.20, "gr": 3.4},
        {"name": "Clash2_VFX", "frame": 27, "scale": 0.85, "color": [1.0, 0.45, 0.08], "sparks": 150, "shake": 0.16, "gr": 3.0},
        {"name": "Clash3_VFX", "frame": 38, "scale": 0.92, "color": [1.0, 0.55, 0.12], "sparks": 170, "shake": 0.18, "gr": 3.2},
        {"name": "Clash4_VFX", "frame": 50, "scale": 1.02, "color": [0.16, 0.78, 1.0], "sparks": 195, "shake": 0.22, "gr": 3.6},
    ):
        registry["spawn_synced_impact_vfx"](
            {
                "name": c_cfg["name"],
                "segment_a": g_seg,
                "segment_b": r_seg,
                "impact_frame": c_cfg["frame"],
                "impact_style": "clash",
                "clash_scale": c_cfg["scale"],
                "clash_duration": 5,
                "ring_duration": 4,
                "ground_duration": 8,
                "primary_color": c_cfg["color"],
                "spark_count": c_cfg["sparks"],
                "spark_lifetime": 13,
                "light_energy": 600.0,
                "light_decay": 6,
                "ground_shockwave": True,
                "ground_radius": c_cfg["gr"],
                "ground_object": "Arena_Floor",
                "camera_name": cam_name,
                "camera_shake_amplitude": c_cfg["shake"],
                "camera_shake_duration": 6,
            }
        )

    registry["spawn_synced_impact_vfx"](
        {
            "name": "StabPierce_VFX",
            "segment_a": g_seg,
            "target_object": rs["chest"],
            "axis_start_object": gs["blade_base"],
            "axis_end_object": gs["blade_tip"],
            "impact_frame": 72,
            "impact_style": "pierce",
            "exit_offset": 0.36,
            "primary_color": [1.0, 0.08, 0.03],
            "core_color": [1.0, 0.80, 0.70],
            "spark_count": 250,
            "spark_speed": 11.8,
            "light_energy": 920.0,
            "ground_shockwave": True,
            "ground_radius": 4.6,
            "ground_duration": 14,
            "spawn_shards": True,
            "shard_count": 12,
            "blast_strength": 680.0,
            "ground_object": "Arena_Floor",
            "camera_name": cam_name,
            "camera_shake_amplitude": 0.26,
            "camera_shake_duration": 14,
        }
    )

    registry["setup_compositor_vfx"](
        {
            "glare_type": "FOG_GLOW",
            "glare_threshold": 1.55,
            "chromatic_aberration": 0.006,
            "impact_frames": [
                {"frame": 16, "style": "flash", "exposure": 0.26, "dispersion": 0.020, "hold_frames": 1},
                {"frame": 27, "style": "flash", "exposure": 0.22, "dispersion": 0.016, "hold_frames": 1},
                {"frame": 38, "style": "flash", "exposure": 0.24, "dispersion": 0.018, "hold_frames": 1},
                {"frame": 50, "style": "flash", "exposure": 0.28, "dispersion": 0.022, "hold_frames": 1},
                {"frame": 72, "style": "monochrome", "exposure": 0.38, "dispersion": 0.036, "hold_frames": 1},
            ],
        }
    )

    bake_res = registry["bake_simulations"]({})
    print("=== PHYSICS & PARTICLES BAKED ===", json.dumps(bake_res))

    blend_out = str(Path(out_mp4).with_suffix(".blend"))
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    print(f"[SAVED] Blend file: {blend_out}")

    if preview_only:
        prev_res = registry["render_preview"](
            {
                "frames": [7, 17, 22, 28, 39, 51, 66, 73, 90, 102, 115],
                "width": 640,
                "height": 360,
                "bake_before_render": False,
                "output_dir": str(ROOT / "dist" / "test_outputs" / "duel_v8_previews"),
                "prefix": "duel_v8",
            }
        )
        print("[PREVIEWS]", json.dumps(prev_res, indent=2))
        return

    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = out_mp4

    print(f"[RENDER] Rendering v8 fast-paced 120-frame duel to {out_mp4} ...")
    bpy.ops.render.render(animation=True)
    print(f"[DONE] Saved MP4: {out_mp4}")


if __name__ == "__main__":
    main()
