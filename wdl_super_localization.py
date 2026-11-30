#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
Watch Dogs: Legion - ALL-IN-ONE SUPER PREKLADATEĽSKÝ NÁSTROJ (SK + CZ)
================================================================================
Jeden skript (spúšťaný cez Spustit_Super_Nastroj.bat), ktorý automaticky vykoná:

[1. SPUSTENIE — príprava na preklad (keď ešte neexistujú original.txt a translated.txt)]
  • Možnosť 1A: Rýchle selektívne rozbalenie oasisstrings.rml + 8 UI fontov
    z data_win64\patch.fat cez UnpackLegion.exe (~2 sekundy).
  • Krok 2: Extrakcia aktuálnych anglických (EN) textov a agresívna deduplikácia
    (398 967 výskytov -> 113 808 unikátnych riadkov, úspora 71,5 %).
    Vytvorí: original.txt, translated.txt, localization_mapping.json.

[KROK 3 — prekladateľ preloží súbor translated.txt (UTF-8, rovnaký počet riadkov)]

[2. SPUSTENIE — zostavenie fontov, prekladu a balíka pre komunitu]
  • Postup 4A: Automatické zloženie chýbajúcej latinskej diakritiky pre VŠETKY
    SLOVENSKÉ aj ČESKÉ znaky (40/40 znakov: áäčďéěíĺľňóôŕřšťúůýž + veľké)
    vo všetkých 4 hlavných UI SDF fontoch (.ffd + _1.xbt).
  • Krok 5: Kompilácia <jazyk>_loc.bin (napr. svk_loc.bin / cz_loc.bin),
    nastavenie dxgi.dll a zabalenie hotového komunitného archívu
    WatchDogsLegion_<JAZYK>_Preklad.zip s 1-klikovým Instalovat_<JAZYK>.bat
    a Odinstalovat_<JAZYK>.bat (hráči na svojom PC nepotrebujú Python!).
================================================================================
"""

import os
import re
import sys
import json
import zlib
import hmac
import shutil
import struct
import hashlib
import zipfile
import tempfile
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple, Optional, Any

DEFAULT_LANG_CODE = "svk"

SCRIPT_DIR = Path(__file__).resolve().parent
TOOLS_DIR = SCRIPT_DIR / "tools"
UNPACK_EXE = TOOLS_DIR / "UnpackLegion" / "UnpackLegion.exe"
FFD_CONVERTER = TOOLS_DIR / "FFDConverter_1.4.0" / "FFDConverter.exe"
HOOK_TEMPLATE_DLL = TOOLS_DIR / "Hook_DLL" / "dxgi.dll"
ORIG_FONTS_BACKUP = TOOLS_DIR / "Original_Game_Fonts"
CUSTOM_FONTS_OUT = SCRIPT_DIR / "custom_fonts" / "ui" / "fonts"

FILE_ORIGINAL = SCRIPT_DIR / "original.txt"
FILE_TRANSLATED = SCRIPT_DIR / "translated.txt"
FILE_MAPPING = SCRIPT_DIR / "localization_mapping.json"

FONT_STEMS = [
    "orwellbold_default",
    "orwellbook_default",
    "t-star_pro_medium_default",
    "tstar_pro_heavy_regular_default",
]

ALL_SK_CZ_CHARS = "áäčďéěíĺľňóôŕřšťúůýžÁÄČĎÉĚÍĹĽŇÓÔŔŘŠŤÚŮÝŽ"

# Všetkých 22 SK + CZ znakov, ktoré môžu v pôvodných fontoch chýbať:
MISSING_SK_CZ_SPECS = [
    (221, "Ý", 89,  "upper_acute"),
    (253, "ý", 121, "lower_acute"),
    (268, "Č", 67,  "upper_caron"),
    (269, "č", 99,  "lower_caron"),
    (270, "Ď", 68,  "upper_caron"),
    (271, "ď", 100, "side_apos_d"),
    (282, "Ě", 69,  "upper_caron"),
    (283, "ě", 101, "lower_caron"),
    (313, "Ĺ", 76,  "upper_acute_L"),
    (314, "ĺ", 108, "asc_acute"),
    (317, "Ľ", 76,  "side_apos_L"),
    (318, "ľ", 108, "side_apos_l"),
    (327, "Ň", 78,  "upper_caron"),
    (328, "ň", 110, "lower_caron"),
    (340, "Ŕ", 82,  "upper_acute"),
    (341, "ŕ", 114, "lower_acute"),
    (344, "Ř", 82,  "upper_caron"),
    (345, "ř", 114, "lower_caron"),
    (356, "Ť", 84,  "upper_caron"),
    (357, "ť", 116, "side_apos_t"),
    (366, "Ů", 85,  "upper_ring"),
    (367, "ů", 117, "lower_ring"),
]


# ==============================================================================
# KONZOLOVÝ VÝSTUP
# ==============================================================================
class Colors:
    CYAN = "\033[96m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    RED = "\033[91m"
    BLUE = "\033[94m"
    BOLD = "\033[1m"
    END = "\033[0m"

    @classmethod
    def enable(cls) -> None:
        if os.name == "nt":
            try:
                import ctypes
                ctypes.windll.kernel32.SetConsoleMode(ctypes.windll.kernel32.GetStdHandle(-11), 7)
            except Exception:
                pass


def log_step(title: str) -> None:
    print(f"\n{Colors.CYAN}{Colors.BOLD}>>> {title}{Colors.END}")


def log_info(msg: str) -> None:
    print(f"{Colors.BLUE}[INFO]{Colors.END} {msg}")


def log_ok(msg: str) -> None:
    print(f"{Colors.GREEN}[ÚSPECH]{Colors.END} {msg}")


def log_warn(msg: str) -> None:
    print(f"{Colors.YELLOW}[UPOZORNENIE]{Colors.END} {msg}")


def log_err(msg: str) -> None:
    print(f"{Colors.RED}[CHYBA]{Colors.END} {msg}")


# ==============================================================================
# VYHĽADANIE HRY A RÝCHLE SELEKTÍVNE ROZBALENIE (MOŽNOSŤ 1A)
# ==============================================================================
def find_or_ask_game_root(saved_root: Optional[str] = None) -> Optional[Path]:
    candidates: List[Path] = []
    if saved_root:
        candidates.append(Path(saved_root))
    candidates.extend([SCRIPT_DIR, SCRIPT_DIR.parent, Path.cwd()])
    for cand in candidates:
        if cand and (cand / "data_win64" / "patch.fat").exists():
            return cand.resolve()

    if "--no-gui" in sys.argv:
        return None

    log_warn("Skript je spustený mimo priečinka hry — otváram okno na výber priečinka Watch Dogs: Legion...")
    ps_cmd = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$d = New-Object System.Windows.Forms.FolderBrowserDialog; "
        "$d.Description = 'Vyberte priečinok s hrou Watch Dogs: Legion (obsahuje bin a data_win64)'; "
        "$d.ShowNewFolderButton = $false; "
        "if ($d.ShowDialog() -eq 'OK') { Write-Output $d.SelectedPath }"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    chosen = res.stdout.strip()
    if chosen and (Path(chosen) / "data_win64" / "patch.fat").exists():
        return Path(chosen).resolve()
    return None


def selective_unpack_1a(game_root: Path) -> Path:
    """Možnosť 1A: Rýchle selektívne rozbalenie oasisstrings.rml a 8 UI fontov (~2 sekundy)."""
    patch_fat = game_root / "data_win64" / "patch.fat"
    out_patch_dir = game_root / "data_win64" / "patch"
    rml_path = out_patch_dir / "languages" / "english" / "oasisstrings.rml"

    if rml_path.exists() and rml_path.stat().st_size > 1_000_000:
        log_ok(f"Súbor oasisstrings.rml je už rozbalený ({rml_path.stat().st_size:,} B) — preskakujem rozbaľovanie.")
        return rml_path

    if not UNPACK_EXE.exists():
        raise FileNotFoundError(f"Chýba nástroj UnpackLegion: {UNPACK_EXE}")

    log_info(f"Rozbaľujem oasisstrings.rml a 8 UI fontov z {patch_fat} (~2 sekundy)...")
    filter_lines = [
        "languages\\english\\oasisstrings.rml",
        "languages\\main_english.loc",
        "ui\\fonts\\orwellbold_default.ffd",
        "ui\\fonts\\orwellbold_default_1.xbt",
        "ui\\fonts\\orwellbook_default.ffd",
        "ui\\fonts\\orwellbook_default_1.xbt",
        "ui\\fonts\\t-star_pro_medium_default.ffd",
        "ui\\fonts\\t-star_pro_medium_default_1.xbt",
        "ui\\fonts\\tstar_pro_heavy_regular_default.ffd",
        "ui\\fonts\\tstar_pro_heavy_regular_default_1.xbt",
    ]
    with tempfile.TemporaryDirectory() as td:
        flt = Path(td) / "essential_filter.txt"
        flt.write_text("\n".join(filter_lines) + "\n", encoding="ascii")
        subprocess.run(
            [str(UNPACK_EXE), "-s", str(patch_fat), str(out_patch_dir), str(flt)],
            cwd=str(UNPACK_EXE.parent),
            input=b"\n",
            capture_output=True,
        )

    if not rml_path.exists():
        raise RuntimeError(f"Rozbalenie zlyhalo — súbor nebol vytvorený: {rml_path}")

    # Ak ešte nemáme zálohu čistých fontov v tools/Original_Game_Fonts, uložíme ju
    unpacked_fonts = out_patch_dir / "ui" / "fonts"
    if unpacked_fonts.exists():
        ORIG_FONTS_BACKUP.mkdir(parents=True, exist_ok=True)
        for stem in FONT_STEMS:
            for suf in (".ffd", "_1.xbt"):
                src_f = unpacked_fonts / f"{stem}{suf}"
                dst_f = ORIG_FONTS_BACKUP / f"{stem}{suf}"
                if src_f.exists() and not dst_f.exists():
                    shutil.copy2(src_f, dst_f)

    log_ok(f"Selektívne rozbalenie dokončené: {rml_path.name} + 8 UI fontov.")
    return rml_path


# ==============================================================================
# KROK 2: EXTRAKCIA EN TEXTOV Z OASISSTRINGS.RML A DEDUPLIKÁCIA
# ==============================================================================
def parse_oasis_rml(rml_path: Path) -> Tuple[List[Dict[str, Any]], List[str]]:
    log_info(f"Parsujem herný RML súbor: {rml_path.name} ({rml_path.stat().st_size:,} B)...")
    data = rml_path.read_bytes()
    size = len(data)

    def read_u32(pos: int) -> Tuple[int, int]:
        b = data[pos]
        pos += 1
        if b == 0xFF:
            return struct.unpack_from("<I", data, pos)[0], pos + 4
        return b, pos

    pos = 2
    stab_size, pos = read_u32(pos)
    _total_nodes, pos = read_u32(pos)
    _total_unknown, pos = read_u32(pos)

    str_start = size - stab_size
    stab = data[str_start:]
    str_cache: Dict[int, str] = {}

    def get_str(off: int) -> str:
        cached = str_cache.get(off)
        if cached is not None:
            return cached
        if off >= len(stab):
            return ""
        end = stab.find(b"\x00", off)
        s = stab[off:].decode("utf-8", errors="replace") if end == -1 else stab[off:end].decode("utf-8", errors="replace")
        str_cache[off] = s
        return s

    entries: List[Dict[str, Any]] = []
    unique_texts: List[str] = []
    text_to_idx: Dict[str, int] = {}
    stack: List[List[Any]] = [[1, "main"]]

    while stack:
        top = stack[-1]
        if top[0] == 0:
            stack.pop()
            continue
        top[0] -= 1
        current_section = top[1]

        name_off, pos = read_u32(pos)
        _val_off, pos = read_u32(pos)
        attr_count, pos = read_u32(pos)
        child_count, pos = read_u32(pos)

        node_name = get_str(name_off)
        attrs: Dict[str, str] = {}
        for _ in range(attr_count):
            pos += 1
            k_off, pos = read_u32(pos)
            v_off, pos = read_u32(pos)
            attrs[get_str(k_off)] = get_str(v_off)

        next_section = current_section
        if node_name == "section":
            next_section = attrs.get("name", current_section)
        elif node_name == "string":
            raw_text = attrs.get("value", "")
            clean_text = raw_text.replace("\r", "[CR]").replace("\n", "[LF]")
            idx = text_to_idx.get(clean_text)
            if idx is None:
                idx = len(unique_texts)
                text_to_idx[clean_text] = idx
                unique_texts.append(clean_text)
            entries.append({
                "section": current_section,
                "enum": attrs.get("enum", ""),
                "line_id": attrs.get("LineId", ""),
                "text_idx": idx,
            })

        if child_count > 0:
            stack.append([child_count, next_section])

    return entries, unique_texts


# ==============================================================================
# POSTUP 4A: AUTOMATICKÁ SYNTÉZA SLOVENSKÝCH + ČESKÝCH SDF FONTOV (40/40 ZNAKOV)
# ==============================================================================
def _extract_patch(pix: bytes, tex_w: int, x: float, y: float, w: float, h: float) -> Tuple[List[List[int]], int, int]:
    ix, iy = max(0, int(round(x))), max(0, int(round(y)))
    iw, ih = max(1, int(round(w))), max(1, int(round(h)))
    return [list(pix[(iy + dy) * tex_w + ix : (iy + dy) * tex_w + ix + iw]) for dy in range(ih)], iw, ih


def _trim_patch(grid: List[List[int]], pad: int = 2) -> Tuple[List[List[int]], int, int]:
    h = len(grid)
    w = len(grid[0]) if h else 0
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if grid[y][x] > 8:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y
    if max_x < min_x:
        return grid, 0, 0
    x0, y0 = max(0, min_x - pad), max(0, min_y - pad)
    x1, y1 = min(w, max_x + 1 + pad), min(h, max_y + 1 + pad)
    return [row[x0:x1] for row in grid[y0:y1]], x0, y0


def _blit_max(canvas: List[List[int]], patch: List[List[int]], dst_x: int, dst_y: int) -> None:
    ch = len(canvas)
    cw = len(canvas[0]) if ch else 0
    for py, prow in enumerate(patch):
        cy = dst_y + py
        if 0 <= cy < ch:
            crow = canvas[cy]
            for px, val in enumerate(prow):
                cx = dst_x + px
                if 0 <= cx < cw and val > crow[cx]:
                    crow[cx] = val


def _find_ink_bounds(grid: List[List[int]], thresh: int = 128) -> Tuple[int, int, int, int]:
    h = len(grid)
    w = len(grid[0]) if h else 0
    min_x, min_y, max_x, max_y = w, h, -1, -1
    for y in range(h):
        for x in range(w):
            if grid[y][x] >= thresh:
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y
    if max_x < min_x:
        return 0, 0, max(0, w - 1), max(0, h - 1)
    return min_x, min_y, max_x, max_y


def _parse_fnt(fnt_path: Path) -> Tuple[List[str], Dict[int, Dict[str, float]], str]:
    lines = fnt_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    header_lines: List[str] = []
    chars: Dict[int, Dict[str, float]] = {}
    footer = "kernings count=0"
    for l in lines:
        if l.startswith(("info ", "common ", "page ")):
            header_lines.append(l)
        elif l.startswith("char id="):
            parts = dict(p.split("=") for p in l.split()[1:] if "=" in p)
            chars[int(parts["id"])] = {k: float(v) for k, v in parts.items()}
        elif l.startswith("kernings "):
            footer = l
    return header_lines, chars, footer


def _format_char_line(c: Dict[str, float]) -> str:
    return (
        f"char id={int(c['id']):<8d}"
        f"x={c['x']:<8.2f}"
        f"y={c['y']:<8.2f}"
        f"width={c['width']:<8.2f}"
        f"height={c['height']:<8.2f}"
        f"xoffset={c['xoffset']:<8.2f}"
        f"yoffset={c['yoffset']:<8.2f}"
        f"xadvance={c['xadvance']:<8.2f}"
        f"page={int(c.get('page', 0)):<8d}"
        f"chnl={int(c.get('chnl', 0)):<8d}"
    )


def _synthesize_sk_cz_glyphs(
    pix: bytes, tex_w: int, chars: Dict[int, Dict[str, float]], trim_pad: int
) -> List[Tuple[Dict[str, float], List[List[int]]]]:
    acute_raw, _, _ = _extract_patch(pix, tex_w, chars[180]["x"], chars[180]["y"], chars[180]["width"], chars[180]["height"])
    acute_patch, _, _ = _trim_patch(acute_raw, pad=2)
    ac_ix0, ac_iy0, ac_ix1, _ = _find_ink_bounds(acute_patch)

    circum_raw, _, _ = _extract_patch(pix, tex_w, chars[710]["x"], chars[710]["y"], chars[710]["width"], chars[710]["height"])
    caron_patch, _, _ = _trim_patch(list(reversed(circum_raw)), pad=2)
    ca_ix0, ca_iy0, ca_ix1, _ = _find_ink_bounds(caron_patch)

    apos_raw, _, _ = _extract_patch(pix, tex_w, chars[8217]["x"], chars[8217]["y"], chars[8217]["width"], chars[8217]["height"])
    apos_patch, _, _ = _trim_patch(apos_raw, pad=2)
    ap_ix0, ap_iy0, ap_ix1, _ = _find_ink_bounds(apos_patch)

    deg_raw, _, _ = _extract_patch(pix, tex_w, chars[176]["x"], chars[176]["y"], chars[176]["width"], chars[176]["height"])
    ring_patch, _, _ = _trim_patch(deg_raw, pad=2)
    r_ix0, r_iy0, r_ix1, _ = _find_ink_bounds(ring_patch)

    def native_ink_top(cid: int) -> float:
        g, _, _ = _extract_patch(pix, tex_w, chars[cid]["x"], chars[cid]["y"], chars[cid]["width"], chars[cid]["height"])
        _, iy0, _, _ = _find_ink_bounds(g)
        return chars[cid]["yoffset"] + iy0

    delta_uc_caron = int(round(native_ink_top(83) - native_ink_top(352)))
    delta_uc_acute = int(round(native_ink_top(67) - native_ink_top(262)))
    delta_lc_caron = int(round(native_ink_top(115) - native_ink_top(353)))
    delta_lc_acute = int(round(native_ink_top(99) - native_ink_top(263)))
    delta_uc_ring  = int(round(native_ink_top(65) - native_ink_top(197)))
    delta_lc_ring  = int(round(native_ink_top(97) - native_ink_top(229)))

    results: List[Tuple[Dict[str, float], List[List[int]]]] = []
    for cid, _ch, base_id, mode in MISSING_SK_CZ_SPECS:
        if cid in chars:
            continue
        b = chars[base_id]
        base_grid, bw, bh = _extract_patch(pix, tex_w, b["x"], b["y"], b["width"], b["height"])
        b_ix0, b_iy0, b_ix1, _ = _find_ink_bounds(base_grid)

        if mode in ("upper_caron", "lower_caron", "upper_acute", "upper_acute_L", "lower_acute", "asc_acute", "upper_ring", "lower_ring"):
            if "caron" in mode:
                acc, a_ix0, a_iy0, a_ix1 = caron_patch, ca_ix0, ca_iy0, ca_ix1
                ink_delta = delta_uc_caron if "upper" in mode else delta_lc_caron
            elif "ring" in mode:
                acc, a_ix0, a_iy0, a_ix1 = ring_patch, r_ix0, r_iy0, r_ix1
                ink_delta = delta_uc_ring if "upper" in mode else delta_lc_ring
            else:
                acc, a_ix0, a_iy0, a_ix1 = acute_patch, ac_ix0, ac_iy0, ac_ix1
                ink_delta = delta_lc_acute if mode == "lower_acute" else delta_uc_acute

            aw, ah = len(acc[0]), len(acc)
            base_dy = max(0, ink_delta + a_iy0 - b_iy0)
            acc_dy = base_dy + b_iy0 - ink_delta - a_iy0
            if acc_dy < 0:
                base_dy -= acc_dy
                acc_dy = 0

            new_w = max(bw, aw + 4)
            new_h = max(bh + base_dy, ah + acc_dy)
            canvas = [[0] * new_w for _ in range(new_h)]
            base_dx = (new_w - bw) // 2
            _blit_max(canvas, base_grid, base_dx, base_dy)

            base_ink_center = base_dx + (b_ix0 + b_ix1) // 2
            acc_ink_w = a_ix1 - a_ix0 + 1
            if mode == "upper_acute_L":
                acc_dx = max(0, min(new_w - aw, base_dx + b_ix0 + 3 - a_ix0))
            else:
                shift = 1 if "acute" in mode else 0
                acc_dx = max(0, min(new_w - aw, base_ink_center - (a_ix0 + acc_ink_w // 2) + shift))

            _blit_max(canvas, acc, acc_dx, acc_dy)
            canvas, crop_x, crop_y = _trim_patch(canvas, pad=trim_pad)
            results.append(({
                "id": float(cid), "x": 0.0, "y": 0.0,
                "width": float(len(canvas[0])), "height": float(len(canvas)),
                "xoffset": b["xoffset"] - base_dx + crop_x,
                "yoffset": b["yoffset"] - base_dy + crop_y,
                "xadvance": b["xadvance"], "page": 0.0, "chnl": 0.0,
            }, canvas))
        else:
            acc = apos_patch
            aw, ah = len(acc[0]), len(acc)
            _, _, stem_right, _ = _find_ink_bounds(base_grid[: max(8, int(bh * 0.40))])
            apos_dx = max(0, stem_right + 3 - ap_ix0)
            apos_dy = max(0, b_iy0 - ap_iy0 - 1)
            new_w, new_h = max(bw, apos_dx + aw), max(bh, apos_dy + ah)
            canvas = [[0] * new_w for _ in range(new_h)]
            _blit_max(canvas, base_grid, 0, 0)
            _blit_max(canvas, acc, apos_dx, apos_dy)
            canvas, crop_x, crop_y = _trim_patch(canvas, pad=trim_pad)
            extra_right = max(0, (apos_dx + ap_ix1) - b_ix1)
            adv_add = 0.5 if mode == "side_apos_L" else round(extra_right * 0.55 * 2) / 2.0
            results.append(({
                "id": float(cid), "x": 0.0, "y": 0.0,
                "width": float(len(canvas[0])), "height": float(len(canvas)),
                "xoffset": b["xoffset"] + crop_x, "yoffset": b["yoffset"] + crop_y,
                "xadvance": b["xadvance"] + adv_add, "page": 0.0, "chnl": 0.0,
            }, canvas))
    return results


def _try_pack_into_atlas(
    orig_pix: bytes,
    tex_w: int,
    tex_h: int,
    existing_chars: Dict[int, Dict[str, float]],
    new_glyphs: List[Tuple[Dict[str, float], List[List[int]]]],
    use_char_rects: bool = True,
) -> Optional[bytearray]:
    pix = bytearray(orig_pix)
    occ = bytearray(tex_w * tex_h)
    for idx, v in enumerate(pix):
        if v > 6:
            occ[idx] = 1
    if use_char_rects:
        for c in existing_chars.values():
            x0, y0 = max(0, int(c["x"])), max(0, int(c["y"]))
            x1, y1 = min(tex_w, int(round(c["x"] + c["width"]))), min(tex_h, int(round(c["y"] + c["height"])))
            for y in range(y0, y1):
                occ[y * tex_w + x0 : y * tex_w + x1] = b"\x01" * (x1 - x0)

    for _, (meta, grid) in sorted(enumerate(new_glyphs), key=lambda item: -(len(item[1][1]) * len(item[1][1][0]))):
        gh, gw = len(grid), len(grid[0])
        placed = False
        for pad in (1, 0):
            tw, th = gw + pad * 2, gh + pad * 2
            for y in range(0, tex_h - th + 1):
                row_base = y * tex_w
                x = 0
                while x <= tex_w - tw:
                    if occ[row_base + x]:
                        x += 1
                        continue
                    if all(not any(occ[(y + dy) * tex_w + x : (y + dy) * tex_w + x + tw]) for dy in range(th)):
                        px_dst, py_dst = x + pad, y + pad
                        for dy in range(gh):
                            for dx in range(gw):
                                val = grid[dy][dx]
                                if val > pix[(py_dst + dy) * tex_w + px_dst + dx]:
                                    pix[(py_dst + dy) * tex_w + px_dst + dx] = val
                        for dy in range(th):
                            occ[(y + dy) * tex_w + x : (y + dy) * tex_w + x + tw] = b"\x01" * tw
                        meta["x"], meta["y"] = float(px_dst), float(py_dst)
                        placed = True
                        break
                    x += 1
                if placed:
                    break
            if placed:
                break
        if not placed:
            return None
    return pix


def build_all_sk_cz_fonts() -> List[Path]:
    """Postup 4A: Zostaví všetkých 8 súborov UI fontov s plnou SK + CZ diakritikou (40/40 znakov)."""
    CUSTOM_FONTS_OUT.mkdir(parents=True, exist_ok=True)
    generated: List[Path] = []

    with tempfile.TemporaryDirectory() as td:
        work_dir = Path(td)
        for stem in FONT_STEMS:
            orig_ffd = ORIG_FONTS_BACKUP / f"{stem}.ffd"
            orig_xbt = ORIG_FONTS_BACKUP / f"{stem}_1.xbt"
            raw_xbt = orig_xbt.read_bytes()
            dds_off = raw_xbt.find(b"DDS ")
            tex_h, tex_w = struct.unpack_from("<II", raw_xbt, dds_off + 12)
            hdr_bytes = raw_xbt[: dds_off + 128]
            orig_pix = raw_xbt[dds_off + 128 :]

            fnt_orig = work_dir / f"{stem}.orig.fnt"
            subprocess.run([str(FFD_CONVERTER), "--ffd2fnt", "-v", "WDL", "-f", str(orig_ffd), "-o", str(fnt_orig)],
                           input=f"{tex_w}\n{tex_h}\n", text=True, capture_output=True, timeout=20)
            header_lines, chars, footer = _parse_fnt(fnt_orig)

            packed_pix: Optional[bytearray] = None
            new_glyphs: List[Tuple[Dict[str, float], List[List[int]]]] = []
            for trim_pad, use_rects in ((2, True), (1, True), (0, True), (1, False)):
                new_glyphs = _synthesize_sk_cz_glyphs(orig_pix, tex_w, chars, trim_pad=trim_pad)
                packed_pix = _try_pack_into_atlas(orig_pix, tex_w, tex_h, chars, new_glyphs, use_char_rects=use_rects)
                if packed_pix is not None:
                    break

            if packed_pix is None:
                raise RuntimeError(f"Nepodarilo sa umiestniť SK+CZ glyfy do atlasu fontu {stem}!")

            for meta, _ in new_glyphs:
                chars[int(meta["id"])] = meta

            fnt_new = work_dir / f"{stem}.skcz.fnt"
            out_lines = list(header_lines) + [f"chars count={len(chars)}"] + [_format_char_line(chars[cid]) for cid in sorted(chars)] + [footer]
            fnt_new.write_text("\n".join(out_lines) + "\n", encoding="utf-8")

            out_ffd = CUSTOM_FONTS_OUT / f"{stem}.ffd"
            out_xbt = CUSTOM_FONTS_OUT / f"{stem}_1.xbt"
            if out_ffd.exists():
                out_ffd.unlink()

            subprocess.run([str(FFD_CONVERTER), "--fnt2ffd", "-v", "WDL", "-f", str(orig_ffd), "-b", str(fnt_new), "-o", str(out_ffd)],
                           input="\n", text=True, capture_output=True, timeout=20)
            out_xbt.write_bytes(hdr_bytes + bytes(packed_pix))

            # Spätné overenie všetkých 40 SK + CZ znakov
            fnt_ver = work_dir / f"{stem}.ver.fnt"
            subprocess.run([str(FFD_CONVERTER), "--ffd2fnt", "-v", "WDL", "-f", str(out_ffd), "-o", str(fnt_ver)],
                           input=f"{tex_w}\n{tex_h}\n", text=True, capture_output=True, timeout=20)
            _, vchars, _ = _parse_fnt(fnt_ver)
            missing = [ch for ch in ALL_SK_CZ_CHARS if ord(ch) not in vchars]
            if missing:
                raise RuntimeError(f"Vo fonte {stem} chýbajú znaky: {missing}")

            log_ok(f"{stem}: {len(vchars)} znakov (overených 40/40 SK+CZ znakov)")
            generated.extend([out_ffd, out_xbt])

    return generated


# ==============================================================================
# KROK 5: KOMPILÁCIA <LANG>_LOC.BIN + DXGI.DLL + KOMUNITNÝ BALÍK
# ==============================================================================
def build_wdlb_loc_bin(entries: List[Dict[str, Any]], translated_lines: List[str], output_bin: Path) -> int:
    wdlb_key = bytes.fromhex("20ce59c0aba096d3287c1f0e282dc852e8380f19775f8719c2decbcd4f183546")
    lines_out: List[str] = []
    seen_ids = set()
    for item in entries:
        lid = str(item.get("line_id", "")).strip()
        if not lid.isdigit() or lid in seen_ids:
            continue
        seen_ids.add(lid)
        raw_text = translated_lines[item["text_idx"]]
        clean_text = raw_text.replace("[CR]", "").replace("[LF]", "<NL>").replace("\r", "").replace("\n", "<NL>")
        lines_out.append(f"{lid}: {clean_text}")

    plain_bytes = "\r\n".join(lines_out).encode("utf-8")
    uncomp_sz = len(plain_bytes)
    crc = zlib.crc32(plain_bytes) & 0xFFFFFFFF

    compressor = zlib.compressobj(level=9, wbits=-15)
    comp_bytes = compressor.compress(plain_bytes) + compressor.flush()
    comp_sz = len(comp_bytes)

    nonce = os.urandom(12)
    encrypted = bytearray(comp_sz)
    for ctr in range((comp_sz + 31) // 32):
        ks = hmac.new(wdlb_key, nonce + struct.pack("<I", ctr), hashlib.sha256).digest()
        start = ctr * 32
        end = min(start + 32, comp_sz)
        for j in range(end - start):
            encrypted[start + j] = comp_bytes[start + j] ^ ks[j]

    header = struct.pack("<4sBBH", b"WDLB", 2, 0, 0) + nonce + struct.pack("<III", uncomp_sz, crc, comp_sz)
    output_bin.write_bytes(header + bytes(encrypted))
    return len(lines_out)


def patch_hook_dll_filename(template_dll: Path, bin_filename: str) -> bytes:
    raw = bytearray(template_dll.read_bytes())
    slot_start = 0x22EC0
    slot_len = 34
    encoded = f"%s\\{bin_filename}".encode("utf-16le") + b"\x00\x00"
    if len(encoded) > slot_len:
        raise ValueError(f"Názov '{bin_filename}' je príliš dlhý (max 13 znakov).")
    raw[slot_start : slot_start + slot_len] = encoded + b"\x00" * (slot_len - len(encoded))
    return bytes(raw)


def generate_player_bats(lang_upper: str, bin_filename: str) -> Tuple[str, str]:
    install_bat = f"""@echo off
chcp 65001 >nul
title Watch Dogs: Legion - Instalacia prekladu ({lang_upper})
set "SELF_BAT=%~f0"
set "SELF_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$raw = [System.IO.File]::ReadAllText($env:SELF_BAT, [System.Text.Encoding]::UTF8); Invoke-Expression $raw.Substring($raw.LastIndexOf('# === PS_START ==='))"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%WDL_SILENT%"=="1" pause
exit /b %EXIT_CODE%

# === PS_START ===
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "   WATCH DOGS: LEGION - INSTALACIA PREKLADU A FONTOV ({lang_upper})" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host ""

$here = $env:SELF_DIR.TrimEnd('\\', '/')
$gameRoot = $null
foreach ($cand in @($here, (Split-Path -Parent $here))) {{
    if ($cand -and (Test-Path (Join-Path $cand "data_win64\\patch.fat"))) {{
        $gameRoot = $cand
        break
    }}
}}

if (-not $gameRoot) {{
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = "Vyberte priecinok s nainstalovanou hrou Watch Dogs: Legion (obsahuje bin a data_win64)"
    $dlg.ShowNewFolderButton = $false
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {{
        if (Test-Path (Join-Path $dlg.SelectedPath "data_win64\\patch.fat")) {{
            $gameRoot = $dlg.SelectedPath
        }} else {{
            Write-Host "[CHYBA] Vo vybranom priecinku sa nenasiel subor data_win64\\patch.fat!" -ForegroundColor Red
            exit 1
        }}
    }} else {{ exit 1 }}
}}

Write-Host "[INFO] Priecinok hry: $gameRoot" -ForegroundColor Gray

$srcBin = Join-Path $here "bin"
$dstBin = Join-Path $gameRoot "bin"
if (-not (Test-Path $dstBin)) {{ New-Item -ItemType Directory -Force -Path $dstBin | Out-Null }}

$srcDll = Join-Path $srcBin "dxgi.dll"
$srcLoc = Join-Path $srcBin "{bin_filename}"
$dstDll = Join-Path $dstBin "dxgi.dll"
$dstLoc = Join-Path $dstBin "{bin_filename}"

if ((Test-Path $srcDll) -and ($srcDll -ne $dstDll)) {{ Copy-Item -Force $srcDll $dstDll }}
if ((Test-Path $srcLoc) -and ($srcLoc -ne $dstLoc)) {{ Copy-Item -Force $srcLoc $dstLoc }}
Write-Host "[OK] Textovy preklad nasadeny: bin\\dxgi.dll + bin\\{bin_filename}" -ForegroundColor Green

$uninstSrc = Join-Path $here "Odinstalovat_{lang_upper}.bat"
$uninstDst = Join-Path $gameRoot "Odinstalovat_{lang_upper}.bat"
if ((Test-Path $uninstSrc) -and ($uninstSrc -ne $uninstDst)) {{ Copy-Item -Force $uninstSrc $uninstDst }}

$fontsSrc = Join-Path $here "ui\\fonts"
if (Test-Path $fontsSrc) {{
    $fontFiles = Get-ChildItem -File $fontsSrc | Sort-Object Name
    $patchFat  = Join-Path $gameRoot "data_win64\\patch.fat"
    $patchDat  = Join-Path $gameRoot "data_win64\\patch.dat"
    $fatBak    = Join-Path $gameRoot "data_win64\\patch.fat.orig_bak"
    if (-not (Test-Path $fatBak)) {{
        Copy-Item -Force $patchFat $fatBak
        Write-Host "[INFO] Vytvorena zaloha povodneho archivu: data_win64\\patch.fat.orig_bak" -ForegroundColor Gray
    }}
    $fontHashes = @{{
        "ui\\fonts\\orwellbold_default.ffd"                = [System.Convert]::ToUInt64("AEE7C61541549E55", 16)
        "ui\\fonts\\orwellbold_default_1.xbt"              = [System.Convert]::ToUInt64("BC2423E09D77A77F", 16)
        "ui\\fonts\\orwellbook_default.ffd"                = [System.Convert]::ToUInt64("BA5EF1725EC8ADCF", 16)
        "ui\\fonts\\orwellbook_default_1.xbt"              = [System.Convert]::ToUInt64("ADB49B02F8775E29", 16)
        "ui\\fonts\\t-star_pro_medium_default.ffd"         = [System.Convert]::ToUInt64("AE4B495F89F60CE4", 16)
        "ui\\fonts\\t-star_pro_medium_default_1.xbt"       = [System.Convert]::ToUInt64("B8DD61F47D3C78F6", 16)
        "ui\\fonts\\tstar_pro_heavy_regular_default.ffd"   = [System.Convert]::ToUInt64("A6A9BD139B3F62F0", 16)
        "ui\\fonts\\tstar_pro_heavy_regular_default_1.xbt" = [System.Convert]::ToUInt64("A206E3C48BDAB3BA", 16)
    }}
    $fatBytes   = [System.IO.File]::ReadAllBytes($fatBak)
    $compactCnt = [BitConverter]::ToUInt32($fatBytes, 24)
    $extPos     = 28 + ([int]$compactCnt * 20)
    $extCnt     = [BitConverter]::ToUInt32($fatBytes, $extPos)
    $extStart   = $extPos + 4
    $origEnd    = [int64]0
    $hmap       = New-Object 'System.Collections.Generic.Dictionary[uint64,int]'
    for ($i = 0; $i -lt $extCnt; $i++) {{
        $off  = $extStart + ($i * 28)
        $rid  = [BitConverter]::ToUInt64($fatBytes, $off)
        $csz  = [BitConverter]::ToUInt32($fatBytes, $off + 8)
        $doff = [BitConverter]::ToInt64($fatBytes, $off + 16)
        if (($doff + [int64]$csz) -gt $origEnd) {{ $origEnd = $doff + [int64]$csz }}
        $hmap[$rid] = $off
    }}
    $fs = [System.IO.File]::Open($patchDat, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
    try {{
        $fs.SetLength($origEnd)
        $fs.Seek($origEnd, [System.IO.SeekOrigin]::Begin) | Out-Null
        foreach ($f in $fontFiles) {{
            $rel = "ui\\fonts\\" + $f.Name
            if (-not $fontHashes.ContainsKey($rel)) {{ continue }}
            $rem = [int]($fs.Position % 16L)
            if ($rem -ne 0) {{ $pad = New-Object byte[] (16 - $rem); $fs.Write($pad, 0, $pad.Length) }}
            $newOff = [uint64]$fs.Position
            $data   = [System.IO.File]::ReadAllBytes($f.FullName)
            $fs.Write($data, 0, $data.Length)
            $h      = [uint64]$fontHashes[$rel]
            $recOff = $hmap[$h]
            [Array]::Copy([BitConverter]::GetBytes($h),                   0, $fatBytes, $recOff,      8)
            [Array]::Copy([BitConverter]::GetBytes([uint32]$data.Length), 0, $fatBytes, $recOff + 8,  4)
            [Array]::Copy([BitConverter]::GetBytes([uint32]$data.Length), 0, $fatBytes, $recOff + 12, 4)
            [Array]::Copy([BitConverter]::GetBytes($newOff),              0, $fatBytes, $recOff + 16, 8)
            [Array]::Copy([BitConverter]::GetBytes([uint32]0),            0, $fatBytes, $recOff + 24, 4)
            Write-Host ("  [OK] Font zapisany: {{0}}" -f $rel) -ForegroundColor Green
        }}
        $fs.Flush()
    }} finally {{
        $fs.Close()
    }}
    [System.IO.File]::WriteAllBytes($patchFat, $fatBytes)
}}

Write-Host ""
Write-Host "======================================================================" -ForegroundColor Green
Write-Host "   HOTOVO! PREKLAD A SK/CZ FONTY SU NAINSTALOVANE!" -ForegroundColor Green
Write-Host "======================================================================" -ForegroundColor Green
"""

    uninstall_bat = f"""@echo off
chcp 65001 >nul
title Watch Dogs: Legion - Odinstalovanie prekladu ({lang_upper})
set "SELF_BAT=%~f0"
set "SELF_DIR=%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$raw = [System.IO.File]::ReadAllText($env:SELF_BAT, [System.Text.Encoding]::UTF8); Invoke-Expression $raw.Substring($raw.LastIndexOf('# === PS_START ==='))"
set "EXIT_CODE=%ERRORLEVEL%"
if not "%WDL_SILENT%"=="1" pause
exit /b %EXIT_CODE%

# === PS_START ===
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$here = $env:SELF_DIR.TrimEnd('\\', '/')
$gameRoot = $null
foreach ($cand in @($here, (Split-Path -Parent $here))) {{
    if ($cand -and (Test-Path (Join-Path $cand "data_win64\\patch.fat"))) {{
        $gameRoot = $cand
        break
    }}
}}
if (-not $gameRoot) {{
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.FolderBrowserDialog
    $dlg.Description = "Vyberte priecinok s hrou Watch Dogs: Legion na odinstalovanie prekladu"
    if ($dlg.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {{ $gameRoot = $dlg.SelectedPath }} else {{ exit 1 }}
}}

$patchFat = Join-Path $gameRoot "data_win64\\patch.fat"
$patchDat = Join-Path $gameRoot "data_win64\\patch.dat"
$fatBak   = Join-Path $gameRoot "data_win64\\patch.fat.orig_bak"
if (Test-Path $fatBak) {{
    $fatBytes   = [System.IO.File]::ReadAllBytes($fatBak)
    $compactCnt = [BitConverter]::ToUInt32($fatBytes, 24)
    $extPos     = 28 + ([int]$compactCnt * 20)
    $extCnt     = [BitConverter]::ToUInt32($fatBytes, $extPos)
    $extStart   = $extPos + 4
    $origEnd    = [int64]0
    for ($i = 0; $i -lt $extCnt; $i++) {{
        $off  = $extStart + ($i * 28)
        $csz  = [BitConverter]::ToUInt32($fatBytes, $off + 8)
        $doff = [BitConverter]::ToInt64($fatBytes, $off + 16)
        if (($doff + [int64]$csz) -gt $origEnd) {{ $origEnd = $doff + [int64]$csz }}
    }}
    if ((Test-Path $patchDat) -and ($origEnd -gt 0)) {{
        $fs = [System.IO.File]::Open($patchDat, [System.IO.FileMode]::Open, [System.IO.FileAccess]::ReadWrite, [System.IO.FileShare]::None)
        try {{ $fs.SetLength($origEnd); $fs.Flush() }} finally {{ $fs.Close() }}
    }}
    Copy-Item -Force $fatBak $patchFat
    Remove-Item -Force $fatBak
    Write-Host "[OK] Obnovene povodne herne archivy data_win64\\patch.fat + patch.dat" -ForegroundColor Green
}}

$dstLoc = Join-Path $gameRoot "bin\\{bin_filename}"
$dstDll = Join-Path $gameRoot "bin\\dxgi.dll"
if (Test-Path $dstLoc) {{ Remove-Item -Force $dstLoc; Write-Host "[OK] Odstraneny bin\\{bin_filename}" -ForegroundColor Green }}
if (Test-Path $dstDll) {{
    $dllBytes = [System.IO.File]::ReadAllBytes($dstDll)
    if ($dllBytes.Length -eq 218112) {{ Remove-Item -Force $dstDll; Write-Host "[OK] Odstraneny lokalizacny bin\\dxgi.dll" -ForegroundColor Green }}
}}
Write-Host "[HOTOVO] Preklad bol kompletne odinstalovany." -ForegroundColor Green
"""
    return install_bat, uninstall_bat


# ==============================================================================
# FÁZA 1 (1. SPUSTENIE) A FÁZA 2 (2. SPUSTENIE)
# ==============================================================================
def run_phase_1_export() -> None:
    Colors.enable()
    print(f"{Colors.CYAN}{Colors.BOLD}")
    print("================================================================================")
    print("   WATCH DOGS: LEGION — FÁZA 1: ROZBALENIE (1A) + EXTRAKCIA EN TEXTOV (KROK 2)")
    print("================================================================================" + Colors.END)

    log_step("1/2  Možnosť 1A — Rýchle selektívne rozbalenie z patch.fat (~2 sekundy)")
    game_root = find_or_ask_game_root()
    if not game_root:
        raise FileNotFoundError("Nebol vybraný platný priečinok s hrou Watch Dogs: Legion (chýba data_win64\\patch.fat).")
    log_info(f"Priečinok hry: {game_root}")

    rml_path = selective_unpack_1a(game_root)

    log_step("2/2  Krok 2 — Extrakcia anglických textov a deduplikácia")
    entries, unique_texts = parse_oasis_rml(rml_path)
    total = len(entries)
    unique = len(unique_texts)
    saved_pct = (1.0 - unique / total) * 100.0 if total else 0.0

    with open(FILE_MAPPING, "w", encoding="utf-8") as f:
        json.dump({
            "version": "3.0",
            "game": "Watch Dogs: Legion",
            "game_root": str(game_root),
            "source_rml": str(rml_path),
            "total_strings": total,
            "unique_count": unique,
            "entries": entries,
        }, f)

    with open(FILE_ORIGINAL, "w", encoding="utf-8", newline="\n") as fo, \
         open(FILE_TRANSLATED, "w", encoding="utf-8", newline="\n") as ft:
        for line in unique_texts:
            fo.write(line + "\n")
            ft.write(line + "\n")

    log_ok(f"Celkový počet textov v hre     : {total:,}")
    log_ok(f"Unikátnych riadkov na preklad  : {unique:,} (zlúčených {saved_pct:.1f} % duplicít!)")
    log_ok(f"Vytvorené súbory               : {FILE_ORIGINAL.name}, {FILE_TRANSLATED.name}, {FILE_MAPPING.name}")

    print(f"""
{Colors.GREEN}{Colors.BOLD}================================================================================
   FÁZA 1 ÚSPEŠNE DOKONČENÁ!
================================================================================{Colors.END}
{Colors.BOLD}TERAZ NASLEDUJE KROK 3 (PREKLAD):{Colors.END}
  1. Otvorte súbor {Colors.YELLOW}translated.txt{Colors.END} (Notepad++, VS Code alebo CAT nástroj).
  2. Preložte texty do slovenčiny alebo češtiny (UTF-8).
     - Nemeňte počet riadkov ({unique:,})!
     - Ponechajte značky [LF], [CR], %s, %d, [CSS_...].
  3. Po uložení {Colors.YELLOW}translated.txt{Colors.END} znova dvakrát kliknite na {Colors.CYAN}Spustit_Super_Nastroj.bat{Colors.END}!
     Druhé spustenie automaticky poskladá SK+CZ fonty (4A) a vytvorí balík pre komunitu (Krok 5).
================================================================================""")


def run_phase_2_build(cli_lang: Optional[str] = None) -> None:
    Colors.enable()
    print(f"{Colors.CYAN}{Colors.BOLD}")
    print("================================================================================")
    print("   WATCH DOGS: LEGION — FÁZA 2: SK+CZ FONTY (4A) + KOMUNITNÝ BALÍK (KROK 5)")
    print("================================================================================" + Colors.END)

    if not FILE_MAPPING.exists():
        raise FileNotFoundError(f"Chýba '{FILE_MAPPING.name}'! Ak chcete začať odznova, zmažte original.txt a translated.txt.")

    mapping = json.loads(FILE_MAPPING.read_text(encoding="utf-8"))
    entries = mapping["entries"]
    expected = mapping["unique_count"]

    if cli_lang:
        lang_code = cli_lang
    elif sys.stdin.isatty():
        ans = input(f"\nZadajte kód jazyka pre výstupný balík [Enter = '{DEFAULT_LANG_CODE}', napr. 'svk' alebo 'cz']: ").strip()
        lang_code = ans if ans else DEFAULT_LANG_CODE
    else:
        lang_code = DEFAULT_LANG_CODE

    lang_clean = re.sub(r"[^a-z0-9]", "", lang_code.lower())
    if not (2 <= len(lang_clean) <= 5):
        raise ValueError(f"Kód jazyka '{lang_code}' musí mať 2 až 5 znakov (napr. 'svk' alebo 'cz').")

    lang_upper = lang_clean.upper()
    bin_filename = f"{lang_clean}_loc.bin"
    release_dir = SCRIPT_DIR / f"WatchDogsLegion_{lang_upper}_Preklad"
    release_zip = SCRIPT_DIR / f"WatchDogsLegion_{lang_upper}_Preklad.zip"

    # Validácia translated.txt
    log_step(f"1/3  Validácia prekladu v {FILE_TRANSLATED.name}")
    orig_lines = [l.rstrip("\r\n") for l in FILE_ORIGINAL.read_text(encoding="utf-8").splitlines()]
    trans_lines = [l.rstrip("\r\n") for l in FILE_TRANSLATED.read_text(encoding="utf-8").splitlines()]

    if len(trans_lines) != expected:
        raise ValueError(
            f"Nesúlad počtu riadkov v {FILE_TRANSLATED.name}!\n"
            f"Očakávaný počet: {expected:,}, Skutočný počet: {len(trans_lines):,} ({len(trans_lines) - expected:+d})."
        )

    changed = sum(1 for o, t in zip(orig_lines, trans_lines) if o.strip() != t.strip())
    log_ok(f"Počet riadkov v poriadku ({expected:,}). Preložených riadkov: {changed:,} ({changed / expected * 100:.2f} %).")

    # Postup 4A: Automatické zloženie SK + CZ diakritiky vo fontoch
    log_step("2/3  Postup 4A — Automatické zloženie chýbajúcej SK a CZ diakritiky vo fontoch")
    font_files = build_all_sk_cz_fonts()

    # Krok 5: Kompilácia <lang>_loc.bin + dxgi.dll + komunitný ZIP balík
    log_step(f"3/3  Krok 5 — Kompilácia '{bin_filename}' a vytvorenie balíka '{release_zip.name}'")
    output_bin = SCRIPT_DIR / bin_filename
    packed_count = build_wdlb_loc_bin(entries, trans_lines, output_bin)
    log_ok(f"Skompilovaný súbor {bin_filename}: {packed_count:,} reťazcov ({output_bin.stat().st_size:,} B)")

    patched_dll = patch_hook_dll_filename(HOOK_TEMPLATE_DLL, bin_filename)

    if release_dir.exists():
        shutil.rmtree(release_dir, ignore_errors=True)
    (release_dir / "bin").mkdir(parents=True, exist_ok=True)
    (release_dir / "ui" / "fonts").mkdir(parents=True, exist_ok=True)

    (release_dir / "bin" / "dxgi.dll").write_bytes(patched_dll)
    shutil.copy2(output_bin, release_dir / "bin" / bin_filename)
    for fp in font_files:
        shutil.copy2(fp, release_dir / "ui" / "fonts" / fp.name)

    inst_bat, uninst_bat = generate_player_bats(lang_upper, bin_filename)
    (release_dir / f"Instalovat_{lang_upper}.bat").write_text(inst_bat, encoding="utf-8")
    (release_dir / f"Odinstalovat_{lang_upper}.bat").write_text(uninst_bat, encoding="utf-8")

    readme_txt = (
        f"Watch Dogs: Legion - Preklad hry + SK/CZ Fonty ({lang_upper})\n"
        f"================================================================\n"
        f"Inštalácia pre hráčov (bez potreby Pythonu alebo externých nástrojov):\n"
        f"1. Rozbaľte celý obsah tohto ZIP archívu do priečinka s hrou\n"
        f"   (alebo kdekoľvek na disk).\n"
        f"2. Dvakrát kliknite na 'Instalovat_{lang_upper}.bat'.\n"
        f"3. Spustite hru!\n\n"
        f"Odinštalovanie:\n"
        f"- Dvakrát kliknite na 'Odinstalovat_{lang_upper}.bat' v priečinku hry.\n"
    )
    (release_dir / f"INSTALACIA_{lang_upper}.txt").write_text(readme_txt, encoding="utf-8")

    with zipfile.ZipFile(release_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(release_dir.rglob("*")):
            if fp.is_file():
                zf.write(fp, fp.relative_to(release_dir).as_posix())

    log_ok(f"Vytvorený hotový balík pre komunitu: {release_zip.name} ({release_zip.stat().st_size:,} B)")

    print(f"""
{Colors.GREEN}{Colors.BOLD}================================================================================
   HOTOVO! PREKLAD A SK+CZ FONTY SÚ ZABALENÉ PRE KOMUNITU!
================================================================================{Colors.END}
  • Balík na zdieľanie hráčom : {Colors.CYAN}{release_zip}{Colors.END}
  • Priečinok s inštalátorom  : {Colors.CYAN}{release_dir}{Colors.END}
  • Stačí zdieľať ZIP súbor — hráči len dvakrát kliknú na {Colors.YELLOW}Instalovat_{lang_upper}.bat{Colors.END}!
================================================================================""")


def main() -> None:
    cli_lang: Optional[str] = None
    for i, arg in enumerate(sys.argv[1:], start=1):
        if arg == "--lang" and i + 1 < len(sys.argv):
            cli_lang = sys.argv[i + 1]
        elif arg.startswith("--lang="):
            cli_lang = arg.split("=", 1)[1]

    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__)
        return

    if "--export" in sys.argv:
        run_phase_1_export()
    elif "--import" in sys.argv:
        run_phase_2_build(cli_lang)
    elif not FILE_ORIGINAL.exists() and not FILE_TRANSLATED.exists():
        run_phase_1_export()
    elif FILE_ORIGINAL.exists() and FILE_TRANSLATED.exists():
        run_phase_2_build(cli_lang)
    else:
        Colors.enable()
        log_err("Nájdený iba jeden zo súborov original.txt / translated.txt!")
        print("Ak chcete spustiť Fázu 1 odznova, zmažte existujúci súbor a spustite Spustit_Super_Nastroj.bat znova.")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[Prerušené používateľom]")
        sys.exit(1)
    except Exception as exc:
        Colors.enable()
        log_err(str(exc))
        sys.exit(1)
