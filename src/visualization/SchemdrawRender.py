from __future__ import annotations
from typing import Dict, List, Tuple, Optional, Any

import itertools
import math
import matplotlib
matplotlib.use('Agg')  # non-interactive backend; must be set before schemdraw imports pyplot
import schemdraw
import schemdraw.elements as elm


# -----------------------------
# Styling
# -----------------------------
_WIRE_COLORS = [
    "#CC79A7", "#E69F00", "#56B4E9", "#F0E442", "#009E73", "#0072B2",
    "#8DA0CB", "#66C2A5", "#FC8D62", "#A6D854", "#FFD92F", "#B3B3B3", "#80B1D3",
]

_GND_WIRE_COLOR = "#000000"

_DEVICE_COLORS = {
    "R": "#2F5597",
    "C": "#6A4C93",
    "L": "#1B7F79",
    "D": "#B03A2E",
    "V": "#196F3D",
    "I": "#7D6608",
    "M": "#1F3A5F",
    "Q": "#4B2E83",
    "E": "#34495E",
    "G": "#3C566E",
    "F": "#5B677A",
    "H": "#4E5D6C",
}

_DEFAULT_DEVICE_COLOR = "#DAA520"
_DOT_COLOR = "#0072B2"


# -----------------------------
# Coordinate helpers
# -----------------------------
def _abs_port_xy(nodes_pos, port_id: str) -> Optional[Tuple[float, float]]:
    """
    Return absolute port center position in ELK coordinate space.

    `port_id` format: "<node_id>:<pin_id>".
    """
    node_id, _ = port_id.split(":", 1)
    node = nodes_pos.get(node_id)
    if not node:
        return None
    port = node.ports.get(port_id)
    if not port:
        return None
    return node.x + port.x + port.w / 2.0, node.y + port.y + port.h / 2.0


def _scale_pt(pt: Tuple[float, float], *, scale: float, flip_y: bool) -> Tuple[float, float]:
    """Apply global scale and optional Y inversion (ELK y-down → schemdraw y-up)."""
    x, y = pt
    return x * scale, (-y if flip_y else y) * scale


# -----------------------------
# Label and color helpers
# -----------------------------
def _label_for_device(dev) -> str:
    """
    Build a compact label for a device:
    - always include instance name
    - include value when present
    - include model for selected element types (e.g. MOS/BJT and dependent sources)
    """
    parts = [dev.name]
    if dev.value:
        parts.append(str(dev.value))
    elif dev.model and dev.ctype.upper() in {"V", "I", "M", "Q", "F", "H"}:
        parts.append(str(dev.model))
    return " ".join(parts)


def _device_color(dev) -> str:
    """Return color for device type; fall back to a default."""
    return _DEVICE_COLORS.get(dev.ctype.upper(), _DEFAULT_DEVICE_COLOR)


# -----------------------------
# Junction markers
# -----------------------------
def _add_ground_symbol(d: schemdraw.Drawing, xy: Tuple[float, float]) -> None:
    """Draw a junction dot plus a ground symbol (if available in schemdraw version)."""
    d.add(elm.Dot().at(xy).color(_DOT_COLOR))
    GroundCls = getattr(elm, "Ground", None) or getattr(elm, "Gnd", None)
    if GroundCls is not None:
        d.add(GroundCls().at(xy).color(_DOT_COLOR))


def _add_junction(
    d: schemdraw.Drawing,
    xy: Tuple[float, float],
    *,
    is_ground: bool = False,
    label: Optional[str] = None,
) -> None:
    """Draw a junction dot, optionally as ground, and an optional label."""
    if is_ground:
        _add_ground_symbol(d, xy)
    else:
        d.add(elm.Dot().at(xy).color(_DOT_COLOR))

    if label:
        d.add(elm.Label().at((xy[0] + 0.25, xy[1] + 0.10)).label(label, color=_DOT_COLOR))


def _add_port_dots(
    d: schemdraw.Drawing,
    ports_abs: Dict[str, Tuple[float, float]],
    *,
    scale: float,
    flip_y: bool,
    dot_color: str = _DOT_COLOR,
) -> None:
    """Draw small dots at p1...p4 port locations if present."""
    for pid in ("p1", "p2", "p3", "p4"):
        xy = ports_abs.get(pid)
        if xy is None:
            continue
        p = _scale_pt(xy, scale=scale, flip_y=flip_y)
        d.add(elm.Dot().at(p).color(dot_color))


# -----------------------------
# Generic device rendering
# -----------------------------
def _draw_two_pin(d: schemdraw.Drawing, dev, p1, p2) -> None:
    """
    Draw a 2-terminal element between points p1 and p2.
    For I/V sources, orientation is chosen from the dominant axis.
    """
    c = dev.ctype.upper()
    label = _label_for_device(dev)
    color = _device_color(dev)

    if c == "R":
        d.add(elm.Resistor().at(p1).to(p2).label(label, color=color).color(color))
        return
    if c == "C":
        d.add(elm.Capacitor().at(p1).to(p2).label(label, color=color).color(color))
        return
    if c == "L":
        d.add(elm.Inductor().at(p1).to(p2).label(label, color=color).color(color))
        return
    if c == "D":
        d.add(elm.Diode().at(p1).to(p2).label(label, color=color).color(color))
        return

    if c in {"V", "I"}:
        a, b = p1, p2
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        horiz = abs(dx) >= abs(dy)

        e = elm.SourceV() if c == "V" else elm.SourceI()
        if horiz:
            e = e.left() if dx >= 0 else e.right()
        else:
            e = e.down() if dy >= 0 else e.up()

        d.add(e.at(b).to(a).label(label, color=color).color(color))
        return

    # F/H fallback when not expanded to 4 pins: render as a simple source symbol
    if c in {"F", "H"}:
        a, b = p1, p2
        dx = b[0] - a[0]
        dy = b[1] - a[1]
        horiz = abs(dx) >= abs(dy)

        e = elm.SourceI() if c == "F" else elm.SourceV()
        if horiz:
            e = e.right() if dx >= 0 else e.left()
        else:
            e = e.up() if dy >= 0 else e.down()

        d.add(e.at(a).to(b).label(label, color=color).color(color))
        return

    d.add(elm.Line().at(p1).to(p2).color(color))


def _draw_multi_pin_box(
    d: schemdraw.Drawing,
    dev,
    node_pos,
    ports_abs: Dict[str, Tuple[float, float]],
    *,
    scale: float,
    flip_y: bool,
) -> None:
    """
    Generic rendering for multi-pin devices: draw a rectangle sized around port positions.

    Label policy:
      - For special devices (M, Q, E, G, F, H): keep existing behavior:
          label = role if present else net (old style)
          annotate only if pin-count > 4 (old style)
      - For all other devices rendered as rectangles:
          label = net (SPICE node name), fallback to pid
          annotate always
    """
    pts_by_pid: Dict[str, Tuple[float, float]] = {
        pid: _scale_pt(abs_xy, scale=scale, flip_y=flip_y)
        for pid, abs_xy in ports_abs.items()
    }
    pts = list(pts_by_pid.values())

    if not pts:
        cx = node_pos.x + node_pos.w / 2.0
        cy = node_pos.y + node_pos.h / 2.0
        cxy = _scale_pt((cx, cy), scale=scale, flip_y=flip_y)

        W, H = 2.4, 1.6
        color = _device_color(dev)
        d.add(
            elm.Rect(corner1=(-W / 2, H / 2), corner2=(W / 2, -H / 2))
            .at(cxy)
            .label(_label_for_device(dev), loc="center")
            .color(color)
        )
        return

    minx = min(x for x, _ in pts)
    maxx = max(x for x, _ in pts)
    miny = min(y for _, y in pts)
    maxy = max(y for _, y in pts)

    cxy = ((minx + maxx) / 2.0, (miny + maxy) / 2.0)

    pad_x = 0.5
    pad_y = 0.5
    W = max(1.4, (maxx - minx) + 2 * pad_x)
    H = max(1.4, (maxy - miny) + 2 * pad_y)

    color = _device_color(dev)
    d.add(
        elm.Rect(corner1=(-W / 2, H / 2), corner2=(W / 2, -H / 2))
        .at(cxy)
        .label(_label_for_device(dev), loc="center")
        .color(color)
    )

    def _side_of_point(x: float, y: float) -> str:
        dx = x - cxy[0]
        dy = y - cxy[1]
        if abs(dx) >= abs(dy):
            return "E" if dx >= 0 else "W"
        return "N" if dy >= 0 else "S"

    ctype = (dev.ctype or "").upper()
    keep_role_labels = ctype in {"M", "Q", "E", "G", "F", "H"}

    role_by_pid = {p.id: (p.role or "") for p in getattr(dev, "pins", [])}
    net_by_pid = {p.id: (p.net or "") for p in getattr(dev, "pins", [])}

    def _pin_label(pid: str) -> str:
        if keep_role_labels:
            r = role_by_pid.get(pid, "")
            if r:
                return str(r)
            n = net_by_pid.get(pid, "")
            return str(n) if n else str(pid)

        # default for all other rectangle devices: SPICE net name
        n = net_by_pid.get(pid, "")
        return str(n) if n else str(pid)

    # annotate policy:
    # - special devices: old behavior (only if >4)
    # - others: always
    pin_count = len(getattr(dev, "pins", []))
    annotate = (pin_count > 4) if keep_role_labels else True

    for pid, (x, y) in pts_by_pid.items():
        d.add(elm.Dot().at((x, y)).color(_DOT_COLOR))

        if not annotate:
            continue

        # --- place pin label outside the box without covering the wire ---
        side = _side_of_point(x, y)

        # outward offset from the pin (perpendicular to the box side)
        off = 0.4
        # small tangential offset to avoid overlapping the dot/wire
        tan = 0.3

        if side == "E":
            tx, ty = x + off, y + tan
        elif side == "W":
            tx, ty = x - off, y + tan
        elif side == "N":
            tx, ty = x + tan, y + off
        else:  # "S"
            tx, ty = x + tan, y - off

        d.add(elm.Label().at((tx, ty)).label(_pin_label(pid), color=_DOT_COLOR))


# -----------------------------
# Exact symbol rendering (ports aligned with ELK)
# -----------------------------
def _mos_kind(dev) -> str:
    """Heuristic MOS type detection from model name: returns 'N' or 'P'."""
    m = (dev.model or "").upper()
    if "PMOS" in m or m.startswith("P"):
        return "P"
    return "N"


_MOS_A_SD = {
    "N": {"h": {"D": (0.0, 0.0), "G": (1.1666666666666665, -0.8333333333333333), "S": (1.6666666666666665, 0.0)}},
    "P": {"h": {"S": (0.0, 0.0), "G": (0.5, -0.8333333333333333), "D": (1.6666666666666665, 0.0)}},
}


def _draw_mosfet_exact(
    d: schemdraw.Drawing,
    dev,
    ports_abs: Dict[str, Tuple[float, float]],
    *,
    scale: float,
    flip_y: bool,
) -> bool:
    """
    Draw a MOSFET symbol so that its anchors match the ELK port positions.
    Returns True if drawn using exact symbol placement, otherwise False.
    """
    if dev.ctype.upper() != "M":
        return False
    if not all(k in ports_abs for k in ("p1", "p2", "p3")):
        return False

    kind = _mos_kind(dev)
    a = dict(_MOS_A_SD[kind]["h"])

    D = _scale_pt(ports_abs["p1"], scale=scale, flip_y=flip_y)
    S = _scale_pt(ports_abs["p3"], scale=scale, flip_y=flip_y)

    ds_layout = math.hypot(S[0] - D[0], S[1] - D[1])
    ds_anchor = math.hypot(a["S"][0] - a["D"][0], a["S"][1] - a["D"][1])
    if ds_anchor < 1e-9:
        return False

    k = ds_layout / ds_anchor
    origin = (D[0] - k * a["D"][0], D[1] - k * a["D"][1])

    color = _device_color(dev)
    label = _label_for_device(dev)

    mos = elm.NMos2().right() if kind == "N" else elm.PMos2().right()
    d.add(mos.at(origin).scale(k).label(label, color=color).color(color))
    return True


def _bjt_kind(dev) -> str:
    """Heuristic BJT type detection from model name: returns 'N' or 'P'."""
    m = (dev.model or "").upper()
    if "PNP" in m or m.startswith("P"):
        return "P"
    return "N"


_BJT_A_SD = {
    "h": {
        "B": (0.0, 0.0),
        "C": (0.7516666666666666, 0.6966666666666667),
        "E": (0.7516666666666666, -0.6966666666666667),
        "START": (0.0, 0.1),
    }
}


def _draw_bjt_exact(
    d: schemdraw.Drawing,
    dev,
    ports_abs: Dict[str, Tuple[float, float]],
    *,
    scale: float,
    flip_y: bool,
) -> bool:
    """
    Draw a BJT symbol so that its anchors match the ELK port positions.
    Returns True if drawn using exact symbol placement, otherwise False.
    """
    if dev.ctype.upper() != "Q":
        return False
    if not all(k in ports_abs for k in ("p1", "p2", "p3")):
        return False

    a = dict(_BJT_A_SD["h"])

    C = _scale_pt(ports_abs["p1"], scale=scale, flip_y=flip_y)
    E = _scale_pt(ports_abs["p3"], scale=scale, flip_y=flip_y)

    ce_layout = math.hypot(C[0] - E[0], C[1] - E[1])
    ce_anchor = math.hypot(a["C"][0] - a["E"][0], a["C"][1] - a["E"][1])
    if ce_anchor < 1e-9:
        return False

    k = ce_layout / ce_anchor
    sx, sy = a["START"]
    origin = (E[0] - k * sx, E[1] - k * sy)

    color = _device_color(dev)
    label = _label_for_device(dev)
    kind = _bjt_kind(dev)

    try:
        bjt = elm.Bjt2(pnp=(kind == "P"))
    except TypeError:
        bjt = elm.Bjt2()

    d.add(bjt.at(origin).scale(k).label(label, color=color).color(color))
    return True


_TRANSACTOR_A_SD = {
    "in_p": (-0.5, 0.0),
    "in_n": (-0.5, -1.5),
    "out_p": (2.65, 0.0),
    "out_n": (2.65, -1.5),
}


def _draw_transactor_exact(
    d: schemdraw.Drawing,
    dev,
    ports_abs: Dict[str, Tuple[float, float]],
    *,
    scale: float,
    flip_y: bool,
) -> bool:
    """
    Draw E/G/F/H transactors with exact anchor matching.

    Required pin contract:
      p1 = OUT+, p2 = OUT-, p3 = IN+, p4 = IN-
    """
    c = dev.ctype.upper()
    if c not in {"E", "G", "F", "H"}:
        return False
    if not all(k in ports_abs for k in ("p1", "p2", "p3", "p4")):
        return False

    out_p = _scale_pt(ports_abs["p1"], scale=scale, flip_y=flip_y)
    in_p = _scale_pt(ports_abs["p3"], scale=scale, flip_y=flip_y)

    ax_inp = _TRANSACTOR_A_SD["in_p"]
    ax_outp = _TRANSACTOR_A_SD["out_p"]

    dist_anchor = math.hypot(ax_outp[0] - ax_inp[0], ax_outp[1] - ax_inp[1])
    if dist_anchor < 1e-9:
        return False

    dist_layout = math.hypot(out_p[0] - in_p[0], out_p[1] - in_p[1])
    if dist_layout < 1e-9:
        return False

    k = dist_layout / dist_anchor
    origin = (in_p[0] - k * ax_inp[0], in_p[1] - k * ax_inp[1])

    color = _device_color(dev)
    label = _label_for_device(dev)

    if c == "E":
        e = elm.VoltageTransactor().right()
    elif c == "G":
        e = elm.TransadmittanceTransactor().right()
    elif c == "F":
        e = elm.CurrentTransactor().right()
    else:
        e = elm.TransimpedanceTransactor().right()

    d.add(e.at(origin).scale(k).label(label, color=color).color(color))
    return True


# -----------------------------
# Public API
# -----------------------------
def render_schemdraw(
    circuit,
    nodes_pos: Dict[str, Any],
    edge_routes: List[Any],
    *,
    scale: float = 1.0,
    flip_y: bool = True,
    show_net_dots: bool = True,
    show_power_labels: bool = True,
    color_wires: bool = True,
) -> schemdraw.Drawing:
    """
    Render a circuit schematic using Schemdraw.

    Inputs:
      - circuit: internal Circuit model (devices/nets with pins)
      - nodes_pos: node and port positions extracted from ELK
      - edge_routes: routed edge polylines extracted from ELK

    Output:
      - a Schemdraw Drawing object that can be exported (SVG/PNG/PDF).
    """
    d = schemdraw.Drawing()

    net_by_id: Dict[str, Any] = {n.id: n for n in circuit.nets.values()}
    net_color: Dict[str, str] = {}
    cyc = itertools.cycle(_WIRE_COLORS)

    def _color_for_net_id(net_id: Optional[str]) -> str:
        """Assign a stable color per net id; special-case ground only."""
        if not color_wires or not net_id:
            return "black"

        n = net_by_id.get(net_id)
        if n is not None and getattr(n, "is_ground", False):
            return _GND_WIRE_COLOR  # ground stays special

        # Power rails now use the same palette as regular nets
        if net_id not in net_color:
            net_color[net_id] = next(cyc)

        return net_color[net_id]

    # -----------------------------
    # 1) Devices
    # -----------------------------
    for dev in circuit.devices:
        node = nodes_pos.get(dev.id)
        if not node:
            continue

        ports_abs: Dict[str, Tuple[float, float]] = {}
        for p in dev.pins:
            port_id = f"{dev.id}:{p.id}"
            abs_xy = _abs_port_xy(nodes_pos, port_id)
            if abs_xy is not None:
                ports_abs[p.id] = abs_xy

        if dev.ctype.upper() == "A":
            _draw_multi_pin_box(d, dev, node, ports_abs, scale=scale, flip_y=flip_y)
            continue

        # 2-terminal elements
        if len(dev.pins) == 2 and "p1" in ports_abs and "p2" in ports_abs:
            p1 = _scale_pt(ports_abs["p1"], scale=scale, flip_y=flip_y)
            p2 = _scale_pt(ports_abs["p2"], scale=scale, flip_y=flip_y)
            _draw_two_pin(d, dev, p1, p2)
            d.add(elm.Dot().at(p1).color(_DOT_COLOR))
            d.add(elm.Dot().at(p2).color(_DOT_COLOR))
            continue

        # Exact transactors
        if dev.ctype.upper() in {"E", "G", "F", "H"}:
            if _draw_transactor_exact(d, dev, ports_abs, scale=scale, flip_y=flip_y):
                _add_port_dots(d, ports_abs, scale=scale, flip_y=flip_y, dot_color=_DOT_COLOR)
            else:
                _draw_multi_pin_box(d, dev, node, ports_abs, scale=scale, flip_y=flip_y)
            continue

        # Exact MOS
        if dev.ctype.upper() == "M":
            if _draw_mosfet_exact(d, dev, ports_abs, scale=scale, flip_y=flip_y):
                _add_port_dots(d, ports_abs, scale=scale, flip_y=flip_y, dot_color=_DOT_COLOR)
            else:
                _draw_multi_pin_box(d, dev, node, ports_abs, scale=scale, flip_y=flip_y)
            continue

        # Exact BJT
        if dev.ctype.upper() == "Q":
            if _draw_bjt_exact(d, dev, ports_abs, scale=scale, flip_y=flip_y):
                _add_port_dots(d, ports_abs, scale=scale, flip_y=flip_y, dot_color=_DOT_COLOR)
            else:
                _draw_multi_pin_box(d, dev, node, ports_abs, scale=scale, flip_y=flip_y)
            continue

        # Generic fallback
        _draw_multi_pin_box(d, dev, node, ports_abs, scale=scale, flip_y=flip_y)

    # -----------------------------
    # 2) Power/ground junction nodes
    # -----------------------------
    if show_net_dots:
        for net in circuit.nets.values():
            node = nodes_pos.get(net.id)
            if not node:
                continue

            net_port_id = f"{net.id}:p1"
            abs_xy = _abs_port_xy(nodes_pos, net_port_id)
            if abs_xy is None:
                abs_xy = (node.x + node.w / 2.0, node.y + node.h / 2.0)

            xy = _scale_pt(abs_xy, scale=scale, flip_y=flip_y)

            label: Optional[str] = None
            if show_power_labels:
                if net.is_ground:
                    label = "GND"
                elif net.is_power:
                    label = net.name

            _add_junction(d, xy, is_ground=net.is_ground, label=label)

    # -----------------------------
    # 3) Wires
    # -----------------------------
    for er in edge_routes:
        color = _color_for_net_id(getattr(er, "net_id", None))
        for poly in er.polylines:
            if len(poly) < 2:
                continue
            pts = [_scale_pt(p, scale=scale, flip_y=flip_y) for p in poly]
            for a, b in zip(pts, pts[1:]):
                d.add(elm.Line().at(a).to(b).color(color))

    return d
