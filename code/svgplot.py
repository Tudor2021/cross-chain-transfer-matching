"""Simple SVG charts without external dependencies (bars, lines, heatmap)."""

from html import escape

W, H = 640, 360
ML, MR, MT, MB = 64, 24, 64, 56
PALETTE = ["#2f6fdf", "#e0702b", "#2a9d6f", "#b5446e", "#7a5cc7", "#8a8a8a"]


def _frame(title, body, xlabel="", ylabel=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="Helvetica, Arial, sans-serif" font-size="12">'
            f'<rect width="{W}" height="{H}" fill="white"/>'
            f'<text x="{W / 2}" y="20" text-anchor="middle" font-size="14" font-weight="bold">'
            f'{escape(title)}</text>{body}'
            f'<text x="{W / 2}" y="{H - 10}" text-anchor="middle">{escape(xlabel)}</text>'
            f'<text transform="translate(16,{H / 2}) rotate(-90)" text-anchor="middle">'
            f'{escape(ylabel)}</text></svg>')


def _yaxis(ymax, ticks=5, fmt="{:.2f}", ymin=0.0):
    out, ph = [], H - MT - MB
    for i in range(ticks + 1):
        v = ymin + (ymax - ymin) * i / ticks
        y = H - MB - ph * i / ticks
        out.append(f'<line x1="{ML}" x2="{W - MR}" y1="{y}" y2="{y}" stroke="#e5e5e5"/>'
                   f'<text x="{ML - 6}" y="{y + 4}" text-anchor="end">{fmt.format(v)}</text>')
    return "".join(out)


def grouped_bars(title, groups, series, values, ylabel="", ymax=1.0):
    """values[s][g] = height of the bar for series s in group g."""
    pw, ph = W - ML - MR, H - MT - MB
    gw = pw / len(groups)
    bw = gw * 0.8 / len(series)
    body = [_yaxis(ymax)]
    for gi, g in enumerate(groups):
        x0 = ML + gi * gw + gw * 0.1
        for si, s in enumerate(series):
            v = values[s][gi]
            h = ph * v / ymax
            x = x0 + si * bw
            body.append(f'<rect x="{x:.1f}" y="{H - MB - h:.1f}" width="{bw - 2:.1f}" height="{h:.1f}" '
                        f'fill="{PALETTE[si % len(PALETTE)]}"/>'
                        f'<text x="{x + bw / 2 - 1:.1f}" y="{H - MB - h - 3:.1f}" text-anchor="middle" '
                        f'font-size="9">{v:.2f}</text>')
        body.append(f'<text x="{ML + gi * gw + gw / 2:.1f}" y="{H - MB + 16}" text-anchor="middle">'
                    f'{escape(str(g))}</text>')
    body.append(_legend(series))
    return _frame(title, "".join(body), "", ylabel)


def lines(title, xs, series, values, xlabel="", ylabel="", ymax=1.0, ymin=0.0):
    pw, ph = W - ML - MR, H - MT - MB
    xmin, xmax = min(xs), max(xs)

    def px(x):
        return ML + pw * (x - xmin) / (xmax - xmin if xmax > xmin else 1)

    def py(v):
        return H - MB - ph * (v - ymin) / (ymax - ymin)

    body = [_yaxis(ymax, ymin=ymin)]
    for x in xs:
        body.append(f'<text x="{px(x):.1f}" y="{H - MB + 16}" text-anchor="middle">{x}</text>')
    for si, s in enumerate(series):
        pts = " ".join(f"{px(x):.1f},{py(v):.1f}" for x, v in zip(xs, values[s]))
        col = PALETTE[si % len(PALETTE)]
        body.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2"/>')
        for x, v in zip(xs, values[s]):
            body.append(f'<circle cx="{px(x):.1f}" cy="{py(v):.1f}" r="3" fill="{col}"/>')
    body.append(_legend(series))
    return _frame(title, "".join(body), xlabel, ylabel)


def heatmap(title, xs, ys, grid, xlabel="", ylabel=""):
    """grid[iy][ix]; colours are normalized over the [min, max] range of the values."""
    pw, ph = W - ML - MR - 40, H - MT - MB
    cw, ch = pw / len(xs), ph / len(ys)
    flat = [v for row in grid for v in row]
    vmin, vmax = min(flat), max(flat)
    body = []
    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            raw = grid[iy][ix]
            v = (raw - vmin) / (vmax - vmin) if vmax > vmin else 0.5
            r, g, b = int(255 - 208 * v), int(255 - 144 * v), int(255 - 32 * v)
            fx, fy = ML + 20 + ix * cw, MT + (len(ys) - 1 - iy) * ch
            tc = "white" if v > 0.6 else "black"
            body.append(f'<rect x="{fx:.1f}" y="{fy:.1f}" width="{cw:.1f}" height="{ch:.1f}" '
                        f'fill="rgb({r},{g},{b})" stroke="white"/>'
                        f'<text x="{fx + cw / 2:.1f}" y="{fy + ch / 2 + 4:.1f}" text-anchor="middle" '
                        f'fill="{tc}">{raw:.3f}</text>')
        body.append(f'<text x="{ML + 14}" y="{MT + (len(ys) - 1 - iy) * ch + ch / 2 + 4:.1f}" '
                    f'text-anchor="end">{escape(str(y))}</text>')
    for ix, x in enumerate(xs):
        body.append(f'<text x="{ML + 20 + ix * cw + cw / 2:.1f}" y="{H - MB + 16}" '
                    f'text-anchor="middle">{escape(str(x))}</text>')
    return _frame(title, "".join(body), xlabel, ylabel)


def _legend(series):
    out = []
    for si, s in enumerate(series):
        x = ML + si * 112
        out.append(f'<rect x="{x}" y="34" width="10" height="10" fill="{PALETTE[si % len(PALETTE)]}"/>'
                   f'<text x="{x + 14}" y="43" font-size="11">{escape(s)}</text>')
    return "".join(out)
