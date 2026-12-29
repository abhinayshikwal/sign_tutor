import json, os


def hand_svg(name):
    path = f"shapes/{name}.json"
    if not os.path.exists(path):
        return None
    with open(path) as f:
        end = json.load(f)
    start = [p[:] for p in end]  # will become the open hand
    bones = []
    for chain in ([1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12],
                  [13, 14, 15, 16], [17, 18, 19, 20]):
        base = end[chain[0]]
        dx, dy = base[0] - end[0][0], base[1] - end[0][1]
        size = (dx * dx + dy * dy) ** 0.5 or 1
        length = 0
        for a, b in zip(chain, chain[1:]):
            length += ((end[b][0] - end[a][0]) ** 2 + (end[b][1] - end[a][1]) ** 2) ** 0.5
            start[b] = [base[0] + dx / size * length, base[1] + dy / size * length]
            bones.append((a, b))
    bones += [(0, 1), (0, 5), (5, 9), (9, 13), (13, 17), (0, 17)]

    every = start + end
    xs, ys = [p[0] for p in every], [p[1] for p in every]
    thick = (max(xs) - min(xs)) / 9
    box = (f"{min(xs) - thick} {min(ys) - thick} "
           f"{max(xs) - min(xs) + 2 * thick} {max(ys) - min(ys) + 2 * thick}")
    lines = ""
    for a, b in bones:
        anim = "".join(
            f'<animate attributeName="{attr}" dur="3s" repeatCount="indefinite" '
            f'keyTimes="0;0.2;0.6;1" values="{start[i][j]};{start[i][j]};{end[i][j]};{end[i][j]}"/>'
            for attr, i, j in (("x1", a, 0), ("y1", a, 1), ("x2", b, 0), ("y2", b, 1)))
        lines += (f'<line stroke="#67e8f9" stroke-width="{thick}" '
                  f'stroke-linecap="round">{anim}</line>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{lines}</svg>'