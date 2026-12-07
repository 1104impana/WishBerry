
import tkinter as tk
import math
import random

WIDTH = 150
HEIGHT = 58

root = tk.Tk()
root.title("A Rose for You")
root.geometry("1250x850")
root.configure(bg="#030303")
root.minsize(750, 600)

# ASCII character palette
CHARS = " .'`^,:;Il!i~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

# Character grid
canvas = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
colors = [["black" for _ in range(WIDTH)] for _ in range(HEIGHT)]

PALETTE = {
    "darkred": "#8b1028",
    "red": "#e51e45",
    "pink": "#ff526f",
    "light": "#ff9baa",
    "green": "#269b42",
    "lightgreen": "#70d878",
}

def put(x, y, char, shade):
    x, y = int(x), int(y)

    if 0 <= x < WIDTH and 0 <= y < HEIGHT:
        canvas[y][x] = char
        colors[y][x] = shade


def draw_stem(frame):

    for y in range(23, 42):

        sway = math.sin(frame * 0.035 + y * 0.1) * 1.2
        x = 50 + sway

        put(x, y, "|", "green")
        put(x + 1, y, ":", "lightgreen")


def draw_leaf(cx, cy, length, angle, frame):

    sway = math.sin(frame * 0.035) * 0.035

    angle += sway

    for y in range(HEIGHT):
        for x in range(WIDTH):

            dx = x - cx
            dy = y - cy

            u = dx * math.cos(angle) + dy * math.sin(angle)
            v = -dx * math.sin(angle) + dy * math.cos(angle)

            width = 0.30 * (1 - abs(u) / length)

            if abs(u) < length and abs(v) < width * length:

                if abs(v) < 0.045:
                    put(x, y, "-", "lightgreen")

                elif math.sin(u * 1.3 + v * 18) > 0:
                    put(x, y, "#", "green")

                else:
                    put(x, y, "%", "lightgreen")


def draw_petals(frame):

    cx = 50
    cy = 13 + math.sin(frame * 0.06) * 0.3

    for y in range(HEIGHT):
        for x in range(WIDTH):

            dx = (x - cx) / 25
            dy = (y - cy) / 12

            r = math.sqrt(dx**2 + dy**2)
            angle = math.atan2(dy, dx)

            edge = (
                0.88
                + 0.09 * math.sin(5 * angle)
                + 0.06 * math.sin(9 * angle)
            )

            if r > edge:
                continue

            folds = math.sin(
                8 * angle + 13 * r
                + math.sin(3 * angle)
                + frame * 0.025
            )

            inner = math.cos(12 * angle - 9 * r)

            light = (
                0.48
                + 0.20 * folds
                + 0.12 * inner
                + 0.22 * (1 - r)
            )

            light = max(0, min(1, light))

            index = int(light * (len(CHARS) - 1))
            char = CHARS[index]

            if r < 0.25:
                spiral = math.sin(angle * 3 + r * 30)

                if spiral > 0.35:
                    char = "@"

            if light > 0.78:
                shade = "light"
            elif light > 0.58:
                shade = "pink"
            elif light > 0.35:
                shade = "red"
            else:
                shade = "darkred"

            put(x, y, char, shade)


def draw_hearts(frame):

    hearts = [
        (13, 8), (85, 10),
        (9, 23), (91, 25),
        (19, 36), (80, 35),
        (30, 5), (72, 6)
    ]

    for i, (x, y) in enumerate(hearts):

        offset = math.sin(frame * 0.07 + i) * 2

        put(x, y + offset, "♥", "pink")


def generate_frame(frame):

    global canvas, colors

    canvas = [[" " for _ in range(WIDTH)] for _ in range(HEIGHT)]
    colors = [["black" for _ in range(WIDTH)] for _ in range(HEIGHT)]

    draw_stem(frame)

    draw_leaf(39, 29, 13, -0.48, frame)
    draw_leaf(61, 27, 12, 0.48, frame)
    draw_leaf(44, 35, 8, -0.8, frame)

    draw_petals(frame)
    draw_hearts(frame)


# -----------------------------
# DESKTOP WINDOW
# -----------------------------

title = tk.Label(
    root,
    text="♡  A LITTLE ROSE FOR YOU  ♡",
    font=("Georgia", 19),
    fg="#ff7188",
    bg="#030303"
)
title.pack(pady=(25, 10))

display = tk.Text(
    root,
    width=WIDTH,
    height=HEIGHT,
    bg="#030303",
    fg="#ff526f",
    font=("Consolas", 3),
    borderwidth=0,
    highlightthickness=0,
    wrap="none",
    padx=5,
    pady=5
)

display.pack(expand=True, fill="both", padx=15)

for name, shade in PALETTE.items():
    display.tag_configure(name, foreground=shade)

display.configure(state="disabled")

message = tk.Label(
    root,
    text="Sending you a little happiness  ♥",
    font=("Georgia", 12, "italic"),
    fg="#ff9baa",
    bg="#030303"
)
message.pack(pady=(5, 20))


frame = 0

def animate():

    global frame

    generate_frame(frame)

    display.configure(state="normal")
    display.delete("1.0", "end")

    for y in range(HEIGHT):

        x = 0

        while x < WIDTH:

            shade = colors[y][x]
            start = x

            while x < WIDTH and colors[y][x] == shade:
                x += 1

            segment = "".join(canvas[y][start:x])

            display.insert("end", segment, shade)

        display.insert("end", "\n")

    display.configure(state="disabled")

    frame += 1

    root.after(100, animate)


animate()
root.mainloop()
