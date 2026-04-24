from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Iterable, List, Optional, Tuple, Dict, Set


# -----------------------------
# Public data structures
# -----------------------------
@dataclass(frozen=True)
class SpiceComponent:
    """
    Parsed SPICE component in a normalized form.

    - name: element instance name (e.g. R1, VDD, M3)
    - ctype: element type letter (e.g. R, C, V, M)
    - pins: ordered list of connected nets (normalized; GND -> "0")
    - value/model/params: additional fields depending on element type
    - raw_params/raw_line: original unstructured tail and source line for debugging/export
    """
    name: str
    ctype: str
    pins: Tuple[str, ...]
    value: Optional[str] = None
    model: Optional[str] = None
    params: Dict[str, str] = field(default_factory=dict)
    raw_params: Tuple[str, ...] = ()
    raw_line: Optional[str] = None

    @property
    def is_two_terminal(self) -> bool:
        return len(self.pins) == 2


@dataclass
class SpiceParseResult:
    """
    Parsing output container.

    - components: parsed elements (instances)
    - directives/models/includes/subckts: preserved directives and raw blocks
    - other_lines: lines that were not recognized as supported elements/directives
    """
    title: Optional[str] = None
    components: List[SpiceComponent] = field(default_factory=list)
    directives: List[str] = field(default_factory=list)
    models: List[str] = field(default_factory=list)
    includes: List[str] = field(default_factory=list)
    subckts: List[str] = field(default_factory=list)
    other_lines: List[str] = field(default_factory=list)


# -----------------------------
# Input normalization
# -----------------------------
def get_spice_lines(spice: Any) -> List[str]:
    """
    Accepts either an object with a `.netlist` attribute or any value convertible to string.
    Returns raw text lines.
    """
    if hasattr(spice, "netlist"):
        nl = getattr(spice, "netlist")
        if isinstance(nl, str):
            return nl.splitlines()
        try:
            return list(nl)
        except TypeError:
            pass
    return str(spice).splitlines()


def _strip_inline_comment(line: str) -> str:
    """Remove inline ';' comments and keep original spacing semantics."""
    if ";" in line:
        line = line.split(";", 1)[0]
    return line.rstrip()


def _is_comment_or_empty(line: str) -> bool:
    """SPICE full-line comments start with '*'. Empty lines are ignored."""
    s = line.strip()
    return (not s) or s.startswith("*")


def _join_continuations(lines: Iterable[str]) -> List[str]:
    """
    Join logical statements:
    - Lines starting with '+' continue the previous logical line.
    - Full-line comments and empty lines are skipped.
    - Inline ';' comments are removed.
    """
    out: List[str] = []
    buf: Optional[str] = None

    for raw in lines:
        line = _strip_inline_comment(raw)
        if _is_comment_or_empty(line):
            continue

        if line.lstrip().startswith("+"):
            cont = line.lstrip()[1:].strip()
            buf = cont if buf is None else f"{buf} {cont}"
        else:
            if buf is not None:
                out.append(buf)
            buf = line.strip()

    if buf is not None:
        out.append(buf)

    return out


def _tokens(line: str) -> List[str]:
    """
    Split by whitespace but keep parenthesis groups together as a single token.
    Example: PULSE(0 5 1u 1u 5m 10m) remains one token.
    """
    raw = line.split()
    out: List[str] = []

    i = 0
    while i < len(raw):
        tok = raw[i]
        if "(" in tok and not tok.endswith(")"):
            buf = [tok]
            depth = tok.count("(") - tok.count(")")
            i += 1
            while i < len(raw) and depth > 0:
                buf.append(raw[i])
                depth += raw[i].count("(") - raw[i].count(")")
                i += 1
            out.append(" ".join(buf))
            continue

        out.append(tok)
        i += 1

    return out


def _net_norm(n: str) -> str:
    """Normalize ground naming to '0'."""
    if n.lower() in {"0", "gnd"}:
        return "0"
    return n


def _split_params(tokens: List[str]) -> Tuple[List[str], Dict[str, str]]:
    """
    Split element tail into:
    - positional tokens (ordered)
    - key=value parameters (stored uppercased by key)
    """
    positional: List[str] = []
    params: Dict[str, str] = {}

    for t in tokens:
        if "=" in t:
            k, v = t.split("=", 1)
            params[k.strip().upper()] = v.strip()
        else:
            positional.append(t)

    return positional, params


def _last_nonparam_as_model(positional: List[str]) -> Tuple[List[str], Optional[str]]:
    """For constructs like X... <pins...> <subcktName>, treat last positional token as 'model'."""
    if not positional:
        return positional, None
    return positional[:-1], positional[-1]


# -----------------------------
# Subcircuit extraction and expansion
# -----------------------------
@dataclass
class _SubcktDef:
    name: str
    ports: List[str]
    body: List[str]        # logical lines inside subckt (already joined)
    raw_block: List[str]   # including .subckt / .ends for preservation


def _parse_subckt_header(tokens: List[str]) -> Tuple[str, List[str]]:
    """
    Parse `.subckt NAME p1 p2 ... [params...]`.
    Ports stop before first `key=value`.
    """
    name = tokens[1]
    ports: List[str] = []

    for tok in tokens[2:]:
        if "=" in tok:
            break
        ports.append(tok)

    return name, ports


def _extract_subckts(logical: List[str]) -> Tuple[Dict[str, _SubcktDef], List[str], List[str]]:
    """
    Extract `.subckt ... .ends` blocks.

    Returns:
      - subckt_table: name -> definition
      - top_level_lines: netlist without subckt blocks
      - all_subckt_raw_lines: flattened raw blocks for result.subckts
    """
    subckts: Dict[str, _SubcktDef] = {}
    top: List[str] = []
    all_subckt_lines: List[str] = []

    i = 0
    while i < len(logical):
        line = logical[i]
        t = _tokens(line)

        if t and t[0].lower() == ".subckt":
            name, ports = _parse_subckt_header(t)
            raw_block = [line]
            body: List[str] = []

            i += 1
            while i < len(logical):
                l2 = logical[i]
                t2 = _tokens(l2)
                raw_block.append(l2)

                if t2 and t2[0].lower() in {".ends", ".end"}:
                    break

                body.append(l2)
                i += 1

            subckts[name] = _SubcktDef(name=name, ports=ports, body=body, raw_block=raw_block)
            all_subckt_lines.extend(raw_block)
            i += 1
            continue

        top.append(line)
        i += 1

    return subckts, top, all_subckt_lines


def _rewrite_nets_in_line(
    line: str,
    mapping: Dict[str, str],
    local_prefix: str,
    formal_ports: Set[str],
) -> str:
    """
    Rewrite net names inside a subckt instance body:
      - formal ports -> mapped to actual nets
      - internal nets -> namespaced with instance prefix (e.g. XU1:<net>)
      - ground remains "0"
    """
    t = _tokens(line)
    if not t:
        return line

    head = t[0]
    if head.startswith("."):
        return line

    ctype = head[0].upper()
    body = t[1:]
    positional, params = _split_params(body)

    def rw(n: str) -> str:
        nn = _net_norm(n)
        if nn in mapping:
            return mapping[nn]
        if nn in formal_ports:
            return mapping.get(nn, nn)
        if nn != "0":
            return f"{local_prefix}{nn}"
        return nn

    def rebuild(new_pos: List[str]) -> str:
        param_tokens = [f"{k}={v}" for k, v in params.items()]
        return " ".join([head] + new_pos + param_tokens)

    if ctype in {"R", "C", "L"} and len(positional) >= 3:
        return rebuild([rw(positional[0]), rw(positional[1])] + positional[2:])

    if ctype in {"V", "I"} and len(positional) >= 2:
        return rebuild([rw(positional[0]), rw(positional[1])] + positional[2:])

    if ctype == "D" and len(positional) >= 3:
        return rebuild([rw(positional[0]), rw(positional[1])] + positional[2:])

    if ctype == "M" and len(positional) >= 5:
        return rebuild([rw(positional[0]), rw(positional[1]), rw(positional[2]), rw(positional[3])] + positional[4:])

    if ctype == "Q" and len(positional) >= 4:
        if len(positional) >= 5:
            return rebuild([rw(positional[0]), rw(positional[1]), rw(positional[2]), rw(positional[3])] + positional[4:])
        return rebuild([rw(positional[0]), rw(positional[1]), rw(positional[2])] + positional[3:])

    if ctype == "J" and len(positional) >= 4:
        return rebuild([rw(positional[0]), rw(positional[1]), rw(positional[2])] + positional[3:])

    if ctype in {"E", "G"} and len(positional) >= 5:
        return rebuild([rw(positional[0]), rw(positional[1]), rw(positional[2]), rw(positional[3])] + positional[4:])

    # For F/H: rewrite only output nets; controller name is not a net
    if ctype in {"F", "H"} and len(positional) >= 4:
        return rebuild([rw(positional[0]), rw(positional[1])] + positional[2:])

    if ctype == "B" and len(positional) >= 2:
        return rebuild([rw(positional[0]), rw(positional[1])] + positional[2:])

    if ctype in {"S", "W"}:
        if len(positional) >= 5:
            return rebuild([rw(positional[0]), rw(positional[1]), rw(positional[2]), rw(positional[3])] + positional[4:])
        if len(positional) >= 3:
            return rebuild([rw(positional[0]), rw(positional[1])] + positional[2:])

    # --- A-device: last positional token is a MODEL name, not a net ---
    if ctype == "A" and len(positional) >= 2:
        pins_part, model_name = _last_nonparam_as_model(positional)
        if model_name is None or not pins_part:
            return line
        return rebuild([rw(x) for x in pins_part] + [model_name])
    # ---------------------------------------------------------------

    if len(positional) >= 2:
        k = min(4, len(positional))
        return rebuild([rw(x) for x in positional[:k]] + positional[k:])

    return line


def _expand_lines(
    lines: List[str],
    subckts: Dict[str, _SubcktDef],
    *,
    max_depth: int,
    depth: int,
    stack: Set[str],
) -> List[str]:
    """
    Expand X-instances by inlining subckt bodies up to max_depth.
    Internal nets are namespaced to avoid collisions.
    """
    out: List[str] = []

    for line in lines:
        t = _tokens(line)
        if not t:
            continue

        head = t[0]
        ctype = head[0].upper()

        if ctype == "X" and not head.startswith("."):
            body = t[1:]
            positional, _params = _split_params(body)

            if len(positional) < 2:
                out.append(line)
                continue

            pins_part, subckt_name = _last_nonparam_as_model(positional)
            if not subckt_name or subckt_name not in subckts:
                out.append(line)
                continue

            if depth >= max_depth or subckt_name in stack:
                out.append(line)
                continue

            sub = subckts[subckt_name]
            if len(pins_part) < len(sub.ports):
                out.append(line)
                continue

            inst_name = head
            local_prefix = f"{inst_name}:"
            formal_ports = set(_net_norm(p) for p in sub.ports)

            mapping = {_net_norm(fp): _net_norm(an) for fp, an in zip(sub.ports, pins_part)}

            rewritten_body: List[str] = [
                _rewrite_nets_in_line(bl, mapping, local_prefix, formal_ports)
                for bl in sub.body
                if not _is_comment_or_empty(bl)
            ]

            out.extend(_expand_lines(
                rewritten_body,
                subckts,
                max_depth=max_depth,
                depth=depth + 1,
                stack=stack | {subckt_name},
            ))
            continue

        out.append(line)

    return out


def _preprocess_and_expand(spice: Any, max_depth: int = 10) -> Tuple[List[str], List[str]]:
    """
    Preprocess input netlist:
      1) join continuations
      2) extract subckt blocks
      3) inline-expand X instances where possible

    Returns:
      - expanded top-level logical lines
      - flattened raw subckt lines for SpiceParseResult.subckts
    """
    lines = get_spice_lines(spice)
    logical = _join_continuations(lines)
    subckts, top, all_subckt_lines = _extract_subckts(logical)
    expanded = _expand_lines(top, subckts, max_depth=max_depth, depth=0, stack=set())
    return expanded, all_subckt_lines


# -----------------------------
# F/H preprocessing (optional controller terminals)
# -----------------------------
def _expand_fh_control_ports(logical_lines: List[str]) -> List[str]:
    """
    Enrich F/H dependent sources when the controlling voltage source is known.

    If the netlist contains:
      Hname n+ n- Vname gain
      Vname a b <...>

    it is rewritten to:
      Hname n+ n- a b gain VCTRL=Vname

    Same for F.

    If the controlling voltage source cannot be resolved, the original F/H line is kept.
    """
    vterm: Dict[str, Tuple[str, str]] = {}

    for line in logical_lines:
        t = _tokens(line)
        if not t:
            continue
        head = t[0]
        if head.startswith("."):
            continue
        if head[0].upper() == "V":
            positional, _params = _split_params(t[1:])
            if len(positional) >= 2:
                vterm[head] = (_net_norm(positional[0]), _net_norm(positional[1]))

    out: List[str] = []

    for line in logical_lines:
        t = _tokens(line)
        if not t:
            out.append(line)
            continue

        head = t[0]
        if head.startswith("."):
            out.append(line)
            continue

        ctype = head[0].upper()
        if ctype not in {"F", "H"}:
            out.append(line)
            continue

        positional, params = _split_params(t[1:])
        if len(positional) < 4:
            out.append(line)
            continue

        n1, n2, vname, gain = positional[0:4]
        rest = positional[4:]

        ctrl = vterm.get(vname)
        if ctrl is None:
            out.append(line)
            continue

        a, b = ctrl
        params2 = dict(params)
        params2.setdefault("VCTRL", vname)

        param_tokens = [f"{k}={v}" for k, v in params2.items()]
        new_pos = [_net_norm(n1), _net_norm(n2), a, b, gain] + rest
        out.append(" ".join([head] + new_pos + param_tokens))

    return out


# -----------------------------
# Main parsing
# -----------------------------
def parse_spice(spice: Any) -> SpiceParseResult:
    """
    Parse a SPICE netlist into SpiceParseResult.

    Supported:
      - Basic elements: R, C, L, V, I, D, M, Q, J, X, A, E, G, F, H, B, S, W
      - Directives: .title, .include, .model, and other dot-directives (preserved)
      - Subcircuits: `.subckt/.ends` blocks are preserved and X instances can be inlined (limited depth)

    Notes:
      - Ground is normalized to "0"
      - Unrecognized lines are kept in `other_lines`
    """
    logical, subckt_raw = _preprocess_and_expand(spice, max_depth=10)
    logical = _expand_fh_control_ports(logical)

    result = SpiceParseResult()
    result.subckts.extend(subckt_raw)

    for line in logical:
        t = _tokens(line)
        if not t:
            continue

        head = t[0]
        low = head.lower()

        if low == ".title":
            result.title = " ".join(t[1:]).strip() or None
            continue

        if low == ".include":
            result.includes.append(line)
            continue

        if low == ".model":
            result.models.append(line)
            continue

        if head.startswith("."):
            result.directives.append(line)
            continue

        ctype = head[0].upper()
        name = head

        if len(t) < 2:
            result.other_lines.append(line)
            continue

        positional, params = _split_params(t[1:])

        def make_component(pins: List[str], *, value=None, model=None, raw_params=()):
            return SpiceComponent(
                name=name,
                ctype=ctype,
                pins=tuple(_net_norm(x) for x in pins),
                value=value,
                model=model,
                params=params,
                raw_params=tuple(raw_params),
                raw_line=line,
            )

        try:
            if ctype in {"R", "C", "L"}:
                if len(positional) < 3:
                    raise ValueError
                n1, n2, value = positional[0], positional[1], positional[2]
                raw_params = positional[3:]
                result.components.append(make_component([n1, n2], value=value, raw_params=raw_params))
                continue

            if ctype in {"V", "I"}:
                if len(positional) < 2:
                    raise ValueError

                n1, n2 = positional[0], positional[1]
                spec = positional[2:]
                value = None
                model = None

                if len(spec) >= 2 and spec[0].upper() == "DC":
                    value = spec[1]
                elif len(spec) == 1:
                    s0 = spec[0]
                    s0u = s0.upper()
                    is_waveform = (
                        "(" in s0 and s0.endswith(")") and
                        (s0u.startswith("PULSE(") or s0u.startswith("SIN(") or s0u.startswith("EXP(")
                         or s0u.startswith("PWL(") or s0u.startswith("SFFM(") or s0u.startswith("AM("))
                    )
                    if is_waveform:
                        model = s0
                    else:
                        value = s0

                result.components.append(make_component([n1, n2], value=value, model=model, raw_params=spec))
                continue

            if ctype == "D":
                if len(positional) < 3:
                    raise ValueError
                a, c, model = positional[0], positional[1], positional[2]
                raw_params = positional[3:]
                result.components.append(make_component([a, c], model=model, raw_params=raw_params))
                continue

            if ctype == "M":
                if len(positional) < 5:
                    raise ValueError
                d, g, s, b, model = positional[0:5]
                raw_params = positional[5:]
                result.components.append(make_component([d, g, s, b], model=model, raw_params=raw_params))
                continue

            if ctype == "Q":
                if len(positional) < 4:
                    raise ValueError
                if len(positional) >= 5:
                    c, b, e, s, model = positional[0:5]
                    raw_params = positional[5:]
                    result.components.append(make_component([c, b, e, s], model=model, raw_params=raw_params))
                else:
                    c, b, e, model = positional[0:4]
                    raw_params = positional[4:]
                    result.components.append(make_component([c, b, e], model=model, raw_params=raw_params))
                continue

            if ctype == "J":
                if len(positional) < 4:
                    raise ValueError
                d, g, s, model = positional[0:4]
                raw_params = positional[4:]
                result.components.append(make_component([d, g, s], model=model, raw_params=raw_params))
                continue

            if ctype == "X":
                if len(positional) < 2:
                    raise ValueError
                pins_part, subckt = _last_nonparam_as_model(positional)
                if not pins_part or subckt is None:
                    raise ValueError
                result.components.append(make_component(pins_part, model=subckt, raw_params=[]))
                continue

            if ctype == "A":
                if len(positional) < 2:
                    raise ValueError
                pins_part, model = _last_nonparam_as_model(positional)
                if not pins_part or model is None:
                    raise ValueError
                result.components.append(make_component(pins_part, model=model, raw_params=[]))
                continue

            if ctype in {"E", "G"}:
                if len(positional) < 5:
                    raise ValueError
                n1, n2, nc1, nc2, gain = positional[0:5]
                raw_params = positional[5:]
                result.components.append(make_component([n1, n2, nc1, nc2], value=gain, raw_params=raw_params))
                continue

            # F/H supported formats:
            #   classic:  F/H n+ n- Vname gain
            #   expanded: F/H n+ n- a b gain ... VCTRL=Vname
            if ctype in {"F", "H"}:
                if len(positional) >= 5:
                    n1, n2, nc1, nc2, gain = positional[0:5]
                    raw_params = positional[5:]
                    vctrl = params.get("VCTRL")
                    result.components.append(
                        make_component([n1, n2, nc1, nc2], value=gain, model=vctrl, raw_params=raw_params)
                    )
                    continue

                if len(positional) >= 4:
                    n1, n2, vname, gain = positional[0:4]
                    raw_params = positional[4:]
                    result.components.append(make_component([n1, n2], value=gain, model=vname, raw_params=raw_params))
                    continue

                raise ValueError

            if ctype == "B":
                if len(positional) < 2:
                    raise ValueError
                n1, n2 = positional[0], positional[1]
                expr = positional[2:]
                result.components.append(make_component([n1, n2], raw_params=expr))
                continue

            if ctype in {"S", "W"}:
                if len(positional) < 3:
                    raise ValueError
                if len(positional) >= 5:
                    n1, n2, nc1, nc2, model = positional[0:5]
                    raw_params = positional[5:]
                    result.components.append(make_component([n1, n2, nc1, nc2], model=model, raw_params=raw_params))
                else:
                    n1, n2, model = positional[0:3]
                    raw_params = positional[3:]
                    result.components.append(make_component([n1, n2], model=model, raw_params=raw_params))
                continue

            # Fallback: keep first up to 4 tokens as potential pins
            pins_guess = positional[:4] if len(positional) >= 2 else positional
            result.components.append(make_component(pins_guess, raw_params=positional[len(pins_guess):]))
            continue

        except ValueError:
            result.other_lines.append(line)
    return result
