#!/usr/bin/env python3
"""
WCST Stimulus Image Generator

Generates all card images for the Wisconsin Card Sorting Test:
  - 64 stimulus cards saved to imgs/  (4 colors x 4 shapes x 4 counts)
  - 4 target pile cards saved to root (R1.png, G2.png, Y3.png, B4.png)

Naming convention: {color}_{shape}_{count}.png
  Colors:  r=Red, g=Green, y=Yellow, b=Blue
  Shapes:  t=Triangle, d=Diamond, x=Cross, c=Circle
  Counts:  1, 2, 3, 4
"""

from PIL import Image, ImageDraw
import os
import math

# --- Card dimensions ---
CARD_W = 300
CARD_H = 300
SHAPE_SIZE = 68   # bounding-box size of each shape

# --- Color palette ---
COLORS = {
    'r': (210,  45,  45),   # Red
    'g': ( 30, 160,  30),   # Green
    'y': (210, 175,   0),   # Yellow
    'b': ( 40,  90, 210),   # Blue
}

# -----------------------------------------------------------------------
# Shape drawing functions — each shape is centered on (cx, cy)
# -----------------------------------------------------------------------

def draw_triangle(draw, cx, cy, size, color):
    h = size * math.sqrt(3) / 2
    pts = [
        (cx,            cy - h * 2 / 3),
        (cx - size / 2, cy + h / 3),
        (cx + size / 2, cy + h / 3),
    ]
    draw.polygon(pts, fill=color)


def draw_diamond(draw, cx, cy, size, color):
    half = size / 2
    pts = [
        (cx,         cy - half),
        (cx + half,  cy),
        (cx,         cy + half),
        (cx - half,  cy),
    ]
    draw.polygon(pts, fill=color)


def draw_cross(draw, cx, cy, size, color):
    arm  = size / 3.5   # arm width (half)
    half = size / 2     # arm length (half)
    pts = [
        (cx - arm, cy - half), (cx + arm, cy - half),
        (cx + arm, cy - arm),  (cx + half, cy - arm),
        (cx + half, cy + arm), (cx + arm, cy + arm),
        (cx + arm, cy + half), (cx - arm, cy + half),
        (cx - arm, cy + arm),  (cx - half, cy + arm),
        (cx - half, cy - arm), (cx - arm, cy - arm),
    ]
    draw.polygon(pts, fill=color)


def draw_circle(draw, cx, cy, size, color):
    r = size / 2
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)


SHAPE_FUNCS = {
    't': draw_triangle,
    'd': draw_diamond,
    'x': draw_cross,
    'c': draw_circle,
}

# -----------------------------------------------------------------------
# Layout: positions for 1–4 shapes on a 300×300 card
# -----------------------------------------------------------------------

def get_positions(count):
    cx, cy = CARD_W // 2, CARD_H // 2
    gap = SHAPE_SIZE + 18          # centre-to-centre distance
    half_gap = gap // 2

    if count == 1:
        return [(cx, cy)]
    elif count == 2:
        return [(cx, cy - half_gap), (cx, cy + half_gap)]
    elif count == 3:
        return [(cx, cy - gap), (cx, cy), (cx, cy + gap)]
    else:   # 4
        return [
            (cx - half_gap, cy - half_gap),
            (cx + half_gap, cy - half_gap),
            (cx - half_gap, cy + half_gap),
            (cx + half_gap, cy + half_gap),
        ]


# -----------------------------------------------------------------------
# Card builder
# -----------------------------------------------------------------------

def make_card(color_key, shape_key, count):
    img  = Image.new('RGB', (CARD_W, CARD_H), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # Rounded-looking border (simple rectangle with slight inset)
    draw.rectangle([3, 3, CARD_W - 4, CARD_H - 4],
                   outline=(160, 160, 160), width=3)

    color    = COLORS[color_key]
    shape_fn = SHAPE_FUNCS[shape_key]

    for cx, cy in get_positions(count):
        shape_fn(draw, float(cx), float(cy), float(SHAPE_SIZE), color)

    return img


# -----------------------------------------------------------------------
# Main: generate all images
# -----------------------------------------------------------------------

def main():
    os.makedirs('imgs', exist_ok=True)

    colors = ['r', 'g', 'y', 'b']
    shapes = ['t', 'd', 'x', 'c']
    counts = [1, 2, 3, 4]

    # 64 stimulus cards → imgs/
    generated = 0
    for color in colors:
        for shape in shapes:
            for count in counts:
                img  = make_card(color, shape, count)
                path = f'imgs/{color}_{shape}_{count}.png'
                img.save(path)
                print(f'  {path}')
                generated += 1

    print(f'\n{generated} stimulus cards saved to imgs/\n')

    # 4 target pile cards → root directory
    pile_cards = [
        ('r', 't', 1, 'R1.png'),   # Pile1: Red    Triangle  ×1
        ('g', 'd', 2, 'G2.png'),   # Pile2: Green  Diamond   ×2
        ('y', 'x', 3, 'Y3.png'),   # Pile3: Yellow Cross     ×3
        ('b', 'c', 4, 'B4.png'),   # Pile4: Blue   Circle    ×4
    ]
    for color, shape, count, filename in pile_cards:
        img = make_card(color, shape, count)
        img.save(filename)
        print(f'  {filename}')

    print(f'\n4 target pile cards saved to root directory.')
    print('\nAll done!')


if __name__ == '__main__':
    main()
