"""Draw an imaginary relief and its compact mark. Regeneration needs Pillow."""

from math import exp, sin, sqrt
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter


ASSETS = Path(__file__).resolve().parents[1] / "assets"
SIZE = 1100
GRID = 96


def height(x, y):
    spine = 0.28 * sin(4.2 * y) + 0.11 * sin(9.0 * y)
    ridge = 0.53 * exp(-((x - spine) ** 2 * 8 + (y + 0.12) ** 2 * 1.65))
    point = 0.34 * exp(-((x + 0.05) ** 2 * 20 + (y + 0.29) ** 2 * 13))
    shoulder = 0.22 * exp(-((x - 0.53) ** 2 * 10 + (y - 0.44) ** 2 * 17))
    ribs = 0.075 * sin(11 * x + 5.2 * y) * sin(10 * y + x) * exp(-(x*x + y*y) * 1.2)
    edge = min(1.0, (1.0 - max(abs(x), abs(y))) * 7.0)
    return max(0.0, (ridge + point + shoulder + ribs) * edge)


def project(x, y, z, drop=0):
    return (550 + x * 228 - y * 219, 600 + x * 121 + y * 137 - z * 353 + drop)


def contour_segments(corners, level):
    crossings = []
    for (x1, y1, a), (x2, y2, b) in zip(corners, corners[1:] + corners[:1]):
        if (a < level <= b) or (b < level <= a):
            fraction = (level - a) / (b - a)
            crossings.append((x1 + fraction * (x2 - x1), y1 + fraction * (y2 - y1)))
    return zip(crossings[::2], crossings[1::2])


def relief():
    image = Image.new("RGBA", (SIZE, SIZE))
    shadow = Image.new("RGBA", image.size)
    shadow_draw = ImageDraw.Draw(shadow)
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    shadow_draw.polygon([project(x, y, 0, 100) for x, y in corners], fill=(24, 53, 65, 45))
    image.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(34)))
    draw = ImageDraw.Draw(image)
    for start, end, fill in [(corners[1], corners[2], "#7699aa"), (corners[2], corners[3], "#37657c")]:
        face = [(*start, 0), (*end, 0), (*end, 72), (*start, 72)]
        draw.polygon([project(x, y, 0, depth) for x, y, depth in face], fill=fill)
        for depth in [10, 23, 36, 51, 65]:
            draw.line([project(*start, 0, depth), project(*end, 0, depth)], fill="#a8c0c8" if start == corners[1] else "#7097a9", width=1)

    axis = [-1 + 2 * i / GRID for i in range(GRID + 1)]
    points = [[(x, y, height(x, y)) for y in axis] for x in axis]
    scenery = []
    for i, x in enumerate(axis[:-1]):
        for j, y in enumerate(axis[:-1]):
            quad = [points[i][j], points[i + 1][j], points[i + 1][j + 1], points[i][j + 1]]
            z = sum(point[2] for point in quad) / 4
            light = 3.5 * (height(x + .012, y) - height(x - .012, y)) + 6 * (height(x, y + .012) - height(x, y - .012))
            change = 87 * z + 33 * light
            color = tuple(int(max(47, min(250, base - change))) for base in (216, 233, 236))
            scenery.append((quad, color))

    # Back to front so steep slopes hide the cells behind them.
    scenery.sort(key=lambda cell: cell[0][0][0] + cell[0][0][1])
    for quad, color in scenery:
        draw.polygon([project(*point) for point in quad], fill=color)
        low = min(point[2] for point in quad)
        high = max(point[2] for point in quad)
        start = max(1, int(low * 27))
        stop = int(high * 27) + 1
        for band in range(start, stop):
            level = band / 27
            line = "#507c8e" if band % 5 == 0 else "#7397a6"
            for a, b in contour_segments(quad, level):
                draw.line([project(*a, level), project(*b, level)], fill=line, width=2 if band % 5 == 0 else 1)
    draw.line([project(*point, 0) for point in corners + corners[:1]], fill="#658b9b", width=2)
    image.save(ASSETS / "relief.webp", quality=88, method=6)


def mark():
    image = Image.new("RGBA", (120, 120))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 118, 118), radius=23, fill="#174c69", outline="#adc4ce", width=2)
    for base_y in [55, 69, 83]:
        path = []
        for x in range(25, 96):
            profile = sqrt(max(0, 1 - ((x - 59) / 35) ** 2))
            path.append((x, base_y - profile * (10 + 5 * sin(x / 8))))
        draw.line(path, fill="#edf4f5", width=5, joint="curve")
    image.resize((80, 80), Image.Resampling.LANCZOS).save(ASSETS / "mark.png", optimize=True)


if __name__ == "__main__":
    relief()
    mark()
