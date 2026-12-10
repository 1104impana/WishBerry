import html
import math
import re
import time
import tkinter as tk
from pathlib import Path
from PIL import ImageGrab
import cv2
import numpy as np

HTML_FILE = Path("daisy.html")

FONT = ("Consolas", 4)

CELL_WIDTH = 3
CELL_HEIGHT = 6

# Pure black background with no visible background dots
BG_COLOR = "#000000"
BG_DOT_CHAR = " "
BG_DOT_COLOR = "#000000"

# Larger vertical span so flowers fill prominently from bottom middle up past the center
TARGET_HEIGHT_FRACTION = 0.80
BOTTOM_MARGIN_ROWS = 1
MIN_SCALE = 0.15
MAX_SCALE = 3.0

# Timing (in seconds) for timelapse growth, outward blooming, and ongoing breathing
GROW_DURATION = 2.2       # Bottom-to-top growth along the plant
BLOOM_LAG = 0.65          # Delay between stem growth and outward petal/leaf opening
BLOOM_DURATION = 1.6      # How long petals/leaves take to unfurl outward

# Vibrant color pops blended subtly into select bloom/leaf cells
PETAL_POPS = ["#ff5d8f", "#ff85a1", "#ffd166", "#ff758f", "#c77dff"]
LEAF_POPS = ["#38b083", "#52b788", "#80ed99", "#48cae4"]

root = tk.Tk()
root.title("Bloom — Timelapse ASCII Flower")
root.geometry("620x520")
root.configure(bg=BG_COLOR)

canvas = tk.Canvas(root, bg=BG_COLOR, highlightthickness=0)
canvas.pack(fill="both", expand=True)

grid: list[list[str]] = []
cells: list[list[int]] = []
art_rows: list[list[tuple[str, str]]] = []
last_size = (0, 0)
start_time = time.monotonic()

frames = []
recording = False

def capture_frame():
    root.update()

    x = canvas.winfo_rootx()
    y = canvas.winfo_rooty()

    width = canvas.winfo_width()
    height = canvas.winfo_height()

    frame = ImageGrab.grab(
        bbox=(x, y, x + width, y + height)
    )

    frames.append(frame)

def start_recording():
    global recording, frames, start_time

    frames = []
    recording = True

    start_time = time.monotonic()

    print("Recording started...")

def stop_recording():
    global recording

    recording = False

    if not frames:
        print("No frames recorded.")
        return

    width, height = frames[0].size

    video = cv2.VideoWriter(
        "flower_animation.mp4",
        cv2.VideoWriter_fourcc(*"mp4v"),
        5,
        (width, height)
    )

    for frame in frames:
        frame = frame.convert("RGB")
        frame = np.array(frame)
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
        video.write(frame)

    video.release()
    print("Saved: flower_animation.mp4")


# Parsed flower points:
# (norm_r, norm_c, anchor_r, anchor_c, ch, color, is_bloom, pop_color, phase)
mapped_points: list[tuple[float, float, float, float, str, str, bool, str | None, float]] = []


def clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    hex_color = hex_color.lstrip("#")
    if len(hex_color) != 6:
        return (230, 230, 230)
    return (
        int(hex_color[0:2], 16),
        int(hex_color[2:4], 16),
        int(hex_color[4:6], 16),
    )


def rgb_to_hex(r: int, g: int, b: int) -> str:
    return (
        f"#{int(clamp(r, 0, 255)):02x}"
        f"{int(clamp(g, 0, 255)):02x}"
        f"{int(clamp(b, 0, 255)):02x}"
    )


def blend_hex(c1: str, c2: str, t: float) -> str:
    t = clamp(t, 0.0, 1.0)
    r1, g1, b1 = hex_to_rgb(c1)
    r2, g2, b2 = hex_to_rgb(c2)
    return rgb_to_hex(
        r1 + (r2 - r1) * t,
        g1 + (g2 - g1) * t,
        b1 + (b2 - b1) * t,
    )


def parse_html_ascii(path: Path) -> list[list[tuple[str, str]]]:
    """Parses colored ASCII spans from the HTML art file and preserves original ASCII characters."""
    if not path.exists():
        return []

    raw_html = path.read_text(encoding="utf-8")
    pre_match = re.search(r"<pre[^>]*>(.*?)</pre>", raw_html, flags=re.S | re.I)
    body = pre_match.group(1) if pre_match else raw_html

    span_pattern = re.compile(
        r'<span\b[^>]*color\s*:\s*(#[0-9a-fA-F]{6})[^>]*>(.*?)</span>',
        flags=re.S | re.I,
    )

    parsed_lines: list[list[tuple[str, str]]] = []
    for raw_line in body.splitlines():
        if not raw_line.strip():
            parsed_lines.append([])
            continue

        line_cells: list[tuple[str, str]] = []
        pos = 0
        for m in span_pattern.finditer(raw_line):
            if m.start() > pos:
                plain = html.unescape(re.sub(r"<[^>]+>", "", raw_line[pos : m.start()]))
                for ch in plain:
                    line_cells.append((ch, BG_DOT_COLOR))

            color = m.group(1).lower()
            inner = html.unescape(re.sub(r"<[^>]+>", "", m.group(2)))
            for ch in inner:
                line_cells.append((ch, color))

            pos = m.end()

        if pos < len(raw_line):
            plain = html.unescape(re.sub(r"<[^>]+>", "", raw_line[pos:]))
            for ch in plain:
                line_cells.append((ch, BG_DOT_COLOR))

        parsed_lines.append(line_cells)

    while parsed_lines and all(ch in (" ", "⠀") for ch, _ in parsed_lines[0]):
        parsed_lines.pop(0)
    while parsed_lines and all(ch in (" ", "⠀") for ch, _ in parsed_lines[-1]):
        parsed_lines.pop()

    return parsed_lines


def build_mapped_points() -> None:
    """Maps non-space ASCII cells with flower/leaf anchors for outward blooming."""
    global mapped_points
    mapped_points = []

    if not art_rows:
        return

    raw_h = len(art_rows)
    raw_w = max((len(r) for r in art_rows), default=1)

    raw_active: list[tuple[int, int, str, str]] = []
    bloom_coords: list[tuple[int, int]] = []
    leaf_coords: list[tuple[int, int]] = []

    for r_idx, row in enumerate(art_rows):
        nr = r_idx / max(1, raw_h - 1)
        for c_idx, (ch, col) in enumerate(row):
            if ch in (" ", "⠀"):
                continue
            raw_active.append((r_idx, c_idx, ch, col))
            if nr < 0.45:
                bloom_coords.append((r_idx, c_idx))
            elif nr < 0.88:
                leaf_coords.append((r_idx, c_idx))

    if bloom_coords:
        bloom_r = sum(p[0] for p in bloom_coords) / len(bloom_coords)
        bloom_c = sum(p[1] for p in bloom_coords) / len(bloom_coords)
    else:
        bloom_r, bloom_c = raw_h * 0.25, raw_w * 0.5

    if leaf_coords:
        leaf_r = sum(p[0] for p in leaf_coords) / len(leaf_coords)
        leaf_c = sum(p[1] for p in leaf_coords) / len(leaf_coords)
    else:
        leaf_r, leaf_c = raw_h * 0.65, raw_w * 0.5

    for r_idx, c_idx, ch, col in raw_active:
        nr = r_idx / max(1, raw_h - 1)
        nc = c_idx / max(1, raw_w - 1)
        is_bloom = nr < 0.45

        ar, ac = (bloom_r, bloom_c) if is_bloom else (leaf_r, leaf_c)

        h_val = ((r_idx * 73856093) ^ (c_idx * 19349663)) & 0xFFFF
        pop_col: str | None = None
        if is_bloom and (h_val % 19 == 0):
            pop_col = PETAL_POPS[(h_val >> 5) % len(PETAL_POPS)]
        elif (not is_bloom) and (h_val % 27 == 0):
            pop_col = LEAF_POPS[(h_val >> 5) % len(LEAF_POPS)]

        phase = ((r_idx * 0.23) + (c_idx * 0.17)) % (2.0 * math.pi)
        mapped_points.append((nr, nc, ar, ac, ch, col, is_bloom, pop_col, phase))


def compute_layout(rows: int, cols: int, raw_h: int, raw_w: int) -> tuple[float, int, int, int, int]:
    """Scales art larger while keeping it anchored toward the bottom middle."""
    desired_h = max(6.0, rows * TARGET_HEIGHT_FRACTION)
    scale = clamp(desired_h / max(1, raw_h), MIN_SCALE, MAX_SCALE)

    scaled_h = max(1, int(round(raw_h * scale)))
    scaled_w = max(1, int(round(raw_w * scale)))

    bottom_row = max(scaled_h, rows - BOTTOM_MARGIN_ROWS)
    offset_r = max(0, bottom_row - scaled_h)
    offset_c = max(0, (cols - scaled_w) // 2)
    return scale, scaled_h, scaled_w, offset_r, offset_c


def animate_timelapse() -> None:
    if not grid or not cells:
        root.after(45, animate_timelapse)
        return

    rows = len(grid)
    cols = len(grid[0])
    elapsed = time.monotonic() - start_time

    next_ch = [[BG_DOT_CHAR for _ in range(cols)] for _ in range(rows)]
    next_col = [[BG_DOT_COLOR for _ in range(cols)] for _ in range(rows)]

    if not art_rows:
        msg = f"Missing HTML file: {HTML_FILE.name}"
        for i, ch in enumerate(msg):
            if 5 + i < cols:
                next_ch[5][5 + i] = ch
                next_col[5][5 + i] = "#ff6677"
    else:
        raw_h = len(art_rows)
        raw_w = max((len(r) for r in art_rows), default=1)
        scale, _, _, offset_r, offset_c = compute_layout(rows, cols, raw_h, raw_w)

        growth_progress = smoothstep(0.0, GROW_DURATION, elapsed)
        front_nr = 1.0 - growth_progress

        for nr, nc, ar, ac, ch, base_col, is_bloom, pop_col, phase in mapped_points:
            if nr < front_nr:
                continue

            band_age = max(0.0, elapsed - (1.0 - nr) * GROW_DURATION * 0.75)
            local_grow = smoothstep(0.0, 0.45, band_age)

            bloom_start_t = (1.0 - nr) * GROW_DURATION * 0.65 + BLOOM_LAG
            bloom_t = smoothstep(bloom_start_t, bloom_start_t + BLOOM_DURATION, elapsed)

            radial_dr = nr * raw_h - ar
            radial_dc = nc * raw_w - ac
            outward_factor = 0.25 + 0.75 * bloom_t

            breath_wave = math.sin(elapsed * 2.1 + phase)
            if is_bloom:
                breathe_dr = 1.2 * breath_wave * bloom_t
                breathe_dc = 1.5 * math.cos(elapsed * 1.9 + phase) * bloom_t
            else:
                breathe_dr = 0.55 * breath_wave * local_grow
                breathe_dc = 0.75 * math.cos(elapsed * 1.6 + phase) * local_grow

            cur_raw_r = ar + radial_dr * outward_factor + breathe_dr
            cur_raw_c = ac + radial_dc * outward_factor + breathe_dc

            gr = int(round(offset_r + cur_raw_r * scale))
            gc = int(round(offset_c + cur_raw_c * scale))

            if 0 <= gr < rows and 0 <= gc < cols:
                col = base_col
                if pop_col and bloom_t > 0.35:
                    pop_mix = (
                        0.65
                        * smoothstep(0.35, 1.0, bloom_t)
                        * (0.7 + 0.3 * (0.5 + 0.5 * breath_wave))
                    )
                    col = blend_hex(col, pop_col, pop_mix)

                glow = 0.85 + 0.22 * (0.5 + 0.5 * breath_wave) * local_grow
                r_rgb, g_rgb, b_rgb = hex_to_rgb(col)
                final_col = rgb_to_hex(r_rgb * glow, g_rgb * glow, b_rgb * glow)

                next_ch[gr][gc] = ch
                next_col[gr][gc] = final_col

    for r in range(rows):
        for c in range(cols):
            ch = next_ch[r][c]
            col = next_col[r][c]
            if grid[r][c] != ch or canvas.itemcget(cells[r][c], "fill") != col:
                grid[r][c] = ch
                canvas.itemconfigure(cells[r][c], text=ch, fill=col)

    if recording:
     capture_frame()

    root.after(45, animate_timelapse)


def restart_timelapse(_event: tk.Event | None = None) -> None:
    global start_time
    start_time = time.monotonic()


def create_grid() -> None:
    global grid, cells
    canvas.delete("all")

    width = canvas.winfo_width()
    height = canvas.winfo_height()

    cols = max(1, width // CELL_WIDTH)
    rows = max(1, height // CELL_HEIGHT)

    grid = [[BG_DOT_CHAR for _ in range(cols)] for _ in range(rows)]
    cells = []

    for r in range(rows):
        row_ids = []
        y = r * CELL_HEIGHT
        for c in range(cols):
            x = c * CELL_WIDTH
            item = canvas.create_text(
                x,
                y,
                text=BG_DOT_CHAR,
                fill=BG_DOT_COLOR,
                font=FONT,
                anchor="nw",
            )
            row_ids.append(item)
        cells.append(row_ids)


def resize_grid(event: tk.Event) -> None:
    global last_size
    new_size = (event.width, event.height)
    if new_size != last_size and event.width > 1 and event.height > 1:
        last_size = new_size
        create_grid()


art_rows = parse_html_ascii(HTML_FILE)
build_mapped_points()
canvas.bind("<Configure>", resize_grid)
canvas.bind("<Button-1>", restart_timelapse)
root.bind("<space>", restart_timelapse)

controls = tk.Frame(root, bg="black")
controls.pack(side="bottom", pady=8)

tk.Button(
    controls,
    text="Start Recording",
    command=start_recording
).pack(side="left", padx=5)

tk.Button(
    controls,
    text="Stop & Save MP4",
    command=stop_recording
).pack(side="left", padx=5)

animate_timelapse()
root.mainloop()