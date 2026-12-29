import json, os

SKIN, EDGE, NAIL = "#f2c19a", "#8a5a3b", "#ffe4dc"
CHAINS = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16], [17, 18, 19, 20]]
PALM = [0, 1, 5, 9, 13, 17]


def hand_svg(name):
    path = f"shapes/{name}.json"
    if not os.path.exists(path):
        return None
    with open(path) as f:
        end = json.load(f)
    start = [p[:] for p in end]  # open hand
    for chain in CHAINS:
        base = end[chain[0]]
        dx, dy = base[0] - end[0][0], base[1] - end[0][1]
        size = (dx * dx + dy * dy) ** 0.5 or 1
        length = 0
        for a, b in zip(chain, chain[1:]):
            length += ((end[b][0] - end[a][0]) ** 2 + (end[b][1] - end[a][1]) ** 2) ** 0.5
            start[b] = [base[0] + dx / size * length, base[1] + dy / size * length]

    every = start + end
    xs, ys = [p[0] for p in every], [p[1] for p in every]
    palm = ((end[5][0] - end[17][0]) ** 2 + (end[5][1] - end[17][1]) ** 2) ** 0.5
    t = palm * 0.34  # finger thickness

    def move(attr, a, b):
        return (f'<animate attributeName="{attr}" dur="4s" repeatCount="indefinite" '
                f'keyTimes="0;0.2;0.6;1" values="{a};{a};{b};{b}"/>')

    def palm_shape(width, color):
        a, b = [" ".join(f"{p[i][0]},{p[i][1]}" for i in PALM) for p in (start, end)]
        return (f'<polygon points="{b}" fill="{color}" stroke="{color}" stroke-width="{width}" '
                f'stroke-linejoin="round">{move("points", a, b)}</polygon>')

    def line(a, b, width, color, cap="round"):
        ends = (("x1", a, 0), ("y1", a, 1), ("x2", b, 0), ("y2", b, 1))
        fixed = " ".join(f'{k}="{end[i][j]}"' for k, i, j in ends)
        anim = "".join(move(k, start[i][j], end[i][j]) for k, i, j in ends)
        return (f'<line {fixed} stroke="{color}" stroke-width="{width}" '
                f'stroke-linecap="{cap}">{anim}</line>')

    fingers = [(list(zip(c, c[1:])), t * size) for c, size in
               zip(CHAINS, (1.15, 1.0, 1.0, 0.96, 0.86))]
    edge = t * 0.14
    # 1. one smooth silhouette: all outlines first, then all skin
    art = palm_shape(t * 1.1 + edge, EDGE)
    art += "".join(line(a, b, w + edge, EDGE) for pairs, w in fingers for a, b in pairs)
    art += palm_shape(t * 1.1, SKIN)
    art += "".join(line(a, b, w, SKIN) for pairs, w in fingers for a, b in pairs)
    # 2. redraw each finger above the knuckle, so overlapping fingers stay visible
    for pairs, w in fingers[1:] + fingers[:1]:
        art += line(*pairs[1], w + edge, EDGE, "butt")
        art += "".join(line(a, b, w + edge, EDGE) for a, b in pairs[2:])
        art += "".join(line(a, b, w, SKIN) for a, b in pairs[1:])
        tip = pairs[-1][1]
        art += (f'<circle cx="{end[tip][0]}" cy="{end[tip][1]}" r="{w * 0.22}" fill="{NAIL}">'
                f'{move("cx", start[tip][0], end[tip][0])}'
                f'{move("cy", start[tip][1], end[tip][1])}</circle>')
    box = f"{min(xs) - t} {min(ys) - t} {max(xs) - min(xs) + 2 * t} {max(ys) - min(ys) + 2 * t}"
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{art}</svg>'
