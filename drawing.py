"""
Helpers for drawing datasets, decision trees, and charts as SVG in Jupyter notebooks.

Decision trees are drawn by looking at their attributes only: a node with a
`label` attribute is a leaf, any other node needs `feature`, `threshold`,
`left` and `right` attributes. A subtree of None is drawn as a question mark
(a part of the tree that has not been built yet).
"""
import math
from html import escape
from typing import Any, Callable, Sequence

from IPython.display import HTML, display

MARGIN = 10        # space around the whole drawing
FONT_SIZE = 12     # font size for most texts
SMALL_FONT = 10    # font size for tick labels and notes
CHAR_WIDTH = 0.6   # approximate width of a character, relative to the font size
H_GAP = 14         # horizontal space between neighboring tree nodes
V_GAP = 34         # vertical space between levels of a tree
COLORS = {0: '#1f5fbf', 1: '#d62728'}  # point colors per class
FILLS = {0: '#dce8f8', 1: '#f8dcdc'}   # region colors per class
HIGHLIGHT = '#2a9d4b'


def svg_document(body: str, width: float, height: float) -> str:
    """
    Wraps SVG elements into a complete SVG image with a white background.
    """
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:g}" height="{height:g}" '
            f'viewBox="0 0 {width:g} {height:g}" font-family="sans-serif">'
            f'<rect width="{width:g}" height="{height:g}" fill="white"/>{body}</svg>')


def show_svg(svg: str):
    """
    Displays an SVG image in a notebook, scrolling horizontally if it is too wide.
    """
    display(HTML(f'<div style="overflow-x: auto; max-width: 100%;">{svg}</div>'))


def show_svgs(svgs: Sequence[str]):
    """
    Displays several SVG images next to each other (wrapping if needed).
    """
    display(HTML('<div style="display: flex; flex-wrap: wrap; gap: 12px; align-items: flex-start;">'
                 + ''.join(svgs) + '</div>'))


def text_width(text: str, font_size: float = FONT_SIZE) -> float:
    return CHAR_WIDTH * font_size * len(text)


def text(x: float, y: float, content: str, size: float = FONT_SIZE, anchor: str = 'middle',
         color: str = 'black', extra: str = '') -> str:
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" text-anchor="{anchor}" '
            f'fill="{color}" {extra}>{escape(content)}</text>')


def marker(x: float, y: float, label: int, size: float = 4, extra: str = '') -> str:
    """
    A data point: a circle for class 0, a cross for class 1.
    """
    color = COLORS[label]
    if label == 1:
        d = size * 1.1
        return (f'<path d="M{x - d:g},{y - d:g}L{x + d:g},{y + d:g}M{x - d:g},{y + d:g}L{x + d:g},{y - d:g}" '
                f'stroke="{color}" stroke-width="2.2" {extra}/>')
    return (f'<circle cx="{x:g}" cy="{y:g}" r="{size:g}" fill="{color}" fill-opacity="0.55" '
            f'stroke="{color}" {extra}/>')


# --- axes ---------------------------------------------------------------------

class Axis:
    """
    Maps data values to pixel positions, linearly or logarithmically.
    """
    def __init__(self, low: float, high: float, start: float, end: float, log: bool = False,
                 ticks: Sequence[float] | None = None, tick_format: Callable[[float], str] = '{:g}'.format):
        self.log = log
        self.low, self.high = low, high
        self.start, self.end = start, end
        self.ticks = ticks if ticks is not None else self.default_ticks()
        self.tick_format = tick_format

    def transform(self, value: float) -> float:
        return math.log10(max(value, 1e-9)) if self.log else value

    def __call__(self, value: float) -> float:
        lo, hi = self.transform(self.low), self.transform(self.high)
        value = min(max(self.transform(value), lo), hi)
        return self.start + (value - lo) / (hi - lo) * (self.end - self.start)

    def default_ticks(self) -> list[float]:
        if self.log:
            ticks = []
            for exponent in range(math.floor(math.log10(self.low)), math.ceil(math.log10(self.high)) + 1):
                for mantissa in (1, 3):
                    tick = mantissa * 10 ** exponent
                    if self.low <= tick <= self.high:
                        ticks.append(tick)
            return ticks
        span = self.high - self.low
        step = 10 ** math.floor(math.log10(span / 4))
        for factor in (1, 2, 2.5, 5, 10):
            if span / (step * factor) <= 6:
                step *= factor
                break
        first = math.ceil(self.low / step) * step
        return [first + i * step for i in range(int((self.high - first) / step + 1e-9) + 1)]


def axis_range(values: Sequence[float], log: bool = False, pad: float = 0.04) -> tuple[float, float]:
    """
    Returns a plotting range covering the given values, with some padding.
    """
    low, high = min(values), max(values)
    if log:
        low, high = math.log10(max(low, 1e-3)), math.log10(max(high, 1e-3))
    if high == low:
        high, low = high + 0.5, low - 0.5
    extra = (high - low) * pad
    low, high = low - extra, high + extra
    return (10 ** low, 10 ** high) if log else (low, high)


def axes_svg(xaxis: Axis, yaxis: Axis, xlabel: str, ylabel: str) -> str:
    """
    Draws a frame with ticks, tick labels and axis labels.
    """
    left, right, bottom, top = xaxis.start, xaxis.end, yaxis.start, yaxis.end
    parts = [f'<rect x="{left:g}" y="{top:g}" width="{right - left:g}" height="{bottom - top:g}" '
             f'fill="none" stroke="#444"/>']
    for tick in xaxis.ticks:
        x = xaxis(tick)
        parts.append(f'<line x1="{x:g}" y1="{bottom:g}" x2="{x:g}" y2="{bottom + 4:g}" stroke="#444"/>')
        parts.append(text(x, bottom + 15, xaxis.tick_format(tick), SMALL_FONT))
    for tick in yaxis.ticks:
        y = yaxis(tick)
        parts.append(f'<line x1="{left - 4:g}" y1="{y:g}" x2="{left:g}" y2="{y:g}" stroke="#444"/>')
        parts.append(text(left - 6, y + 3.5, yaxis.tick_format(tick), SMALL_FONT, anchor='end'))
    parts.append(text((left + right) / 2, bottom + 32, xlabel))
    parts.append(text(MARGIN + 4, (top + bottom) / 2, ylabel,
                      extra=f'transform="rotate(-90 {MARGIN + 4:g} {(top + bottom) / 2:g})" '
                            'dominant-baseline="hanging"'))
    return ''.join(parts)


def legend_svg(x: float, y: float, names: dict[int, str]) -> str:
    parts = []
    for label, name in names.items():
        parts.append(marker(x + 5, y - 4, label))
        parts.append(text(x + 14, y, name, SMALL_FONT, anchor='start'))
        x += 22 + text_width(name, SMALL_FONT)
    return ''.join(parts)


# --- scatter plots with decision regions --------------------------------------

def tree_regions(tree: Any, xfeature: str, yfeature: str) -> list[tuple[float, float, float, float, Any]]:
    """
    Returns the rectangles `(x0, x1, y0, y1, leaf)` a tree on two features
    divides the plane into (leaf is None for parts not built yet).
    """
    regions = []

    def visit(node, x0, x1, y0, y1):
        if node is None or hasattr(node, 'label'):
            regions.append((x0, x1, y0, y1, node))
        elif node.feature == xfeature:
            visit(node.left, x0, min(x1, node.threshold), y0, y1)
            visit(node.right, max(x0, node.threshold), x1, y0, y1)
        elif node.feature == yfeature:
            visit(node.left, x0, x1, y0, min(y1, node.threshold))
            visit(node.right, x0, x1, max(y0, node.threshold), y1)
        else:
            raise ValueError(f"the tree splits on {node.feature!r}, but only {xfeature!r} and "
                             f"{yfeature!r} can be drawn; train a tree on these two features only")

    visit(tree, -math.inf, math.inf, -math.inf, math.inf)
    return regions


def scatter_svg(points: Sequence[tuple[float, float]], labels: Sequence[int],
                xlabel: str, ylabel: str, xlog: bool = False, ylog: bool = False,
                xrange: tuple[float, float] | None = None, yrange: tuple[float, float] | None = None,
                xticks=None, yticks=None, xformat=None, yformat=None,
                regions=None, legend: dict[int, str] | None = None, tooltips: Sequence[str] | None = None,
                title: str = '', width: float = 460, height: float = 340, point_size: float = 3.5) -> str:
    """
    Returns an SVG scatter plot of two-dimensional points colored by label.
    `regions` are rectangles `(x0, x1, y0, y1, label)` to shade in the
    background (label None draws a hatched, undecided region).
    """
    left, right = MARGIN + 52, width - MARGIN
    top, bottom = MARGIN + (22 if title or legend else 4), height - MARGIN - 38
    xrange = xrange or axis_range([p[0] for p in points], xlog)
    yrange = yrange or axis_range([p[1] for p in points], ylog)
    xaxis = Axis(*xrange, left, right, xlog, xticks, xformat or '{:g}'.format)
    yaxis = Axis(*yrange, bottom, top, ylog, yticks, yformat or '{:g}'.format)
    parts = ['<defs><pattern id="undecided" width="6" height="6" patternUnits="userSpaceOnUse" '
             'patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="#ccc" '
             'stroke-width="2"/></pattern></defs>']
    for x0, x1, y0, y1, label in regions or []:
        px0, px1 = xaxis(max(x0, xrange[0])), xaxis(min(x1, xrange[1]))
        py0, py1 = yaxis(min(y1, yrange[1])), yaxis(max(y0, yrange[0]))
        fill = 'url(#undecided)' if label is None else FILLS[label]
        parts.append(f'<rect x="{px0:g}" y="{py0:g}" width="{max(px1 - px0, 0):g}" '
                     f'height="{max(py1 - py0, 0):g}" fill="{fill}" stroke="#999" stroke-width="0.5"/>')
    parts.append(axes_svg(xaxis, yaxis, xlabel, ylabel))
    # draw the rarer class on top
    order = sorted(range(len(points)), key=lambda i: labels[i] == 1)
    for i in order:
        tip = f'<title>{escape(tooltips[i])}</title>' if tooltips else ''
        point = marker(xaxis(points[i][0]), yaxis(points[i][1]), labels[i], point_size)
        parts.append(f'<g>{tip}{point}</g>' if tip else point)
    if title:
        parts.append(text(left, MARGIN + 10, title, anchor='start', extra='font-weight="bold"'))
    if legend:
        x = right - sum(22 + text_width(name, SMALL_FONT) for name in legend.values())
        parts.append(legend_svg(x, MARGIN + 10, legend))
    return svg_document(''.join(parts), width, height)


def strip_svg(values: Sequence[float], labels: Sequence[int], xlabel: str,
              marks: Sequence[tuple[float, str, bool]] = (), log: bool = False,
              xformat=None, width: float = 620, title: str = '') -> str:
    """
    Returns an SVG plot of one-dimensional values colored by label, with
    vertical marks `(position, text, highlighted)` drawn between them.
    """
    height = 118 + (16 if title else 0)
    left, right = MARGIN + 10, width - MARGIN - 10
    base = height - MARGIN - 40
    xaxis = Axis(*axis_range(list(values), log, pad=0.06), left, right, log, None, xformat or '{:g}'.format)
    parts = [f'<line x1="{left:g}" y1="{base:g}" x2="{right:g}" y2="{base:g}" stroke="#444"/>']
    for tick in xaxis.ticks:
        x = xaxis(tick)
        parts.append(f'<line x1="{x:g}" y1="{base:g}" x2="{x:g}" y2="{base + 4:g}" stroke="#444"/>')
        parts.append(text(x, base + 15, xaxis.tick_format(tick), SMALL_FONT))
    parts.append(text((left + right) / 2, base + 32, xlabel))
    for i, (position, note, highlighted) in enumerate(marks):
        x = xaxis(position)
        color = HIGHLIGHT if highlighted else '#888'
        weight = 'font-weight="bold"' if highlighted else ''
        y_text = base - 34 - (i % 2) * 13
        parts.append(f'<line x1="{x:g}" y1="{y_text + 3:g}" x2="{x:g}" y2="{base + 2:g}" stroke="{color}" '
                     f'stroke-width="{2 if highlighted else 1}" stroke-dasharray="{"" if highlighted else "3,2"}"/>')
        parts.append(text(x, y_text, note, SMALL_FONT, color=color, extra=weight))
    # stack points with equal values
    stacked = {}
    for value, label in sorted(zip(values, labels), key=lambda pair: pair[1]):
        x = xaxis(value)
        count = stacked.get(round(x), 0)
        stacked[round(x)] = count + 1
        parts.append(marker(x, base - 9 - 9 * count, label, 4))
    if title:
        parts.append(text(left, MARGIN + 8, title, anchor='start', extra='font-weight="bold"'))
    return svg_document(''.join(parts), width, height)


# --- line charts ----------------------------------------------------------------

def line_chart_svg(xs: Sequence[float], series: dict[str, tuple[Sequence[float], str, bool]],
                   xlabel: str, ylabel: str, yrange: tuple[float, float] = (0, 1),
                   width: float = 520, height: float = 300, title: str = '') -> str:
    """
    Returns an SVG line chart. `series` maps a name to `(ys, color, dashed)`.
    Values of None or NaN are left out.
    """
    left, right = MARGIN + 46, width - MARGIN - 120
    top, bottom = MARGIN + (22 if title else 6), height - MARGIN - 38
    xaxis = Axis(min(xs), max(xs), left, right)
    xaxis.ticks = list(xs) if len(xs) <= 15 else xaxis.ticks
    yaxis = Axis(*yrange, bottom, top)
    parts = []
    for tick in yaxis.ticks:
        y = yaxis(tick)
        parts.append(f'<line x1="{left:g}" y1="{y:g}" x2="{right:g}" y2="{y:g}" stroke="#eee"/>')
    parts.append(axes_svg(xaxis, yaxis, xlabel, ylabel))
    for i, (name, (ys, color, dashed)) in enumerate(series.items()):
        valid = [(x, y) for x, y in zip(xs, ys) if y is not None and y == y]  # skip None and NaN
        points = [(xaxis(x), yaxis(y)) for x, y in valid]
        dash = 'stroke-dasharray="5,3"' if dashed else ''
        path = ' '.join(f'{x:g},{y:g}' for x, y in points)
        parts.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2" {dash}/>')
        for (x, y), (_, value) in zip(points, valid):
            parts.append(f'<circle cx="{x:g}" cy="{y:g}" r="2.5" fill="{color}">'
                         f'<title>{escape(name)}: {value:.3f}</title></circle>')
        ly = top + 8 + 18 * i
        parts.append(f'<line x1="{right + 12:g}" y1="{ly:g}" x2="{right + 32:g}" y2="{ly:g}" '
                     f'stroke="{color}" stroke-width="2" {dash}/>')
        parts.append(text(right + 37, ly + 4, name, SMALL_FONT, anchor='start'))
    if title:
        parts.append(text(left, MARGIN + 10, title, anchor='start', extra='font-weight="bold"'))
    return svg_document(''.join(parts), width, height)


# --- decision trees -----------------------------------------------------------

def is_leaf(node: Any) -> bool:
    return hasattr(node, 'label')


def tree_svg(tree: Any,
             describe_split: Callable[[str, float], tuple[str, str, str]],
             describe_leaf: Callable[[Any], str],
             counts: Callable[[Any], tuple[int, int] | None] | None = None,
             path: set | None = None,
             max_nodes: int = 400) -> str:
    """
    Returns an SVG image of a decision tree.

    `describe_split(feature, threshold)` returns the text of an inner node and
    the labels of its left and right edge. `describe_leaf(label)` returns the
    text of a leaf. `counts(node)` optionally returns how many training
    examples of class 0 and 1 reach the node. Nodes in `path` (a set of ids)
    are highlighted.
    """
    path = path or set()
    nodes = []  # (node, depth, parent index, is left child), depth first

    def collect(node, depth, parent, left):
        nodes.append((node, depth, parent, left))
        if len(nodes) > max_nodes:
            raise ValueError(f"tree has more than {max_nodes} nodes; "
                             "limit its depth or increase max_nodes")
        if node is not None and not is_leaf(node):
            index = len(nodes) - 1
            collect(node.left, depth + 1, index, True)
            collect(node.right, depth + 1, index, False)

    collect(tree, 0, None, None)

    # texts and box sizes
    boxes = []
    for node, _, _, _ in nodes:
        if node is None:
            lines = ['?']
        elif is_leaf(node):
            lines = [describe_leaf(node.label)]
        else:
            lines = [describe_split(node.feature, node.threshold)[0]]
        count = counts(node) if counts and node is not None else None
        if count is not None:
            lines.append(f"{count[0]} legit / {count[1]} fraud")
        width = max(text_width(lines[0]), text_width(lines[-1], SMALL_FONT)) + 16
        boxes.append((lines, width, 22 + (14 if count is not None else 0)))
    box_height = max(height for _, _, height in boxes)

    # place leaves from left to right, center parents above their children
    children = {i: [] for i in range(len(nodes))}
    for i, (_, _, parent, _) in enumerate(nodes):
        if parent is not None:
            children[parent].append(i)
    xs = {}
    right_edge = {}
    next_x = MARGIN

    def shift(i, delta):
        xs[i] += delta
        depth = nodes[i][1]
        right_edge[depth] = max(right_edge[depth], xs[i] + boxes[i][1] / 2)
        for child in children[i]:
            shift(child, delta)

    def place(i):
        nonlocal next_x
        depth, half = nodes[i][1], boxes[i][1] / 2
        if children[i]:
            for child in children[i]:
                place(child)
            x = (xs[children[i][0]] + xs[children[i][-1]]) / 2
            overlap = right_edge.get(depth, MARGIN - H_GAP) + H_GAP - (x - half)
            if overlap > 0:
                for child in children[i]:
                    shift(child, overlap)
                x += overlap
        else:
            x = max(next_x, right_edge.get(depth, MARGIN - H_GAP) + H_GAP) + half
        xs[i] = x
        right_edge[depth] = x + half
        next_x = max(next_x, x + half + H_GAP)

    place(0)

    def top(depth):
        return MARGIN + depth * (box_height + V_GAP)

    parts = []
    for i, (node, depth, parent, left) in enumerate(nodes):
        if parent is None:
            continue
        x1, y1 = xs[parent], top(depth - 1) + boxes[parent][2]
        x2, y2 = xs[i], top(depth)
        on_path = id(node) in path and id(nodes[parent][0]) in path
        style = f'stroke="{HIGHLIGHT}" stroke-width="3"' if on_path else 'stroke="#888"'
        parts.append(f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" {style}/>')
        parent_node = nodes[parent][0]
        _, yes, no = describe_split(parent_node.feature, parent_node.threshold)
        label = yes if left else no
        lx, ly = (x1 + x2) / 2, (y1 + y2) / 2 + 4
        parts.append(f'<rect x="{lx - text_width(label, SMALL_FONT) / 2 - 2:g}" y="{ly - 10:g}" '
                     f'width="{text_width(label, SMALL_FONT) + 4:g}" height="13" fill="white"/>')
        parts.append(text(lx, ly, label, SMALL_FONT, color='#555'))
    for i, (node, depth, _, _) in enumerate(nodes):
        lines, width, height = boxes[i]
        x, y = xs[i] - width / 2, top(depth)
        if node is None:
            fill, stroke, color = 'white', '#999', '#999'
        elif is_leaf(node):
            fill, stroke, color = FILLS.get(node.label, '#eee'), COLORS.get(node.label, '#444'), 'black'
        else:
            fill, stroke, color = '#f4f4f4', '#444', 'black'
        dash = 'stroke-dasharray="4,3"' if node is None else ''
        width_px = 3 if id(node) in path else 1
        stroke = HIGHLIGHT if id(node) in path else stroke
        parts.append(f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" rx="5" '
                     f'fill="{fill}" stroke="{stroke}" stroke-width="{width_px}" {dash}/>')
        parts.append(text(xs[i], y + 15, lines[0], color=color))
        if len(lines) > 1:
            parts.append(text(xs[i], y + 29, lines[1], SMALL_FONT, color='#555'))
    total_width = max(right_edge.values()) + MARGIN
    total_height = top(max(depth for _, depth, _, _ in nodes)) + box_height + MARGIN
    return svg_document(''.join(parts), total_width, total_height)
