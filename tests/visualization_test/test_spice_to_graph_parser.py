import unittest

from src.visualization.SpiceToGraphParser import (
    get_spice_lines,
    parse_spice,
)


def as_spice_text(lines: list[str]) -> str:
    return "\n".join(lines) + "\n"


class TestGetSpiceLines(unittest.TestCase):


    def test_accepts_object_with_netlist_str(self):
        class X:
            netlist = "R1 a b 1k\n.end\n"

        lines = get_spice_lines(X())
        self.assertEqual(lines, ["R1 a b 1k", ".end"])

    def test_accepts_object_with_netlist_iterable(self):
        class X:
            netlist = ["R1 a b 1k", ".end"]

        lines = get_spice_lines(X())
        self.assertEqual(lines, ["R1 a b 1k", ".end"])

    def test_fallback_to_string(self):
        lines = get_spice_lines("R1 a b 1k\n.end\n")
        self.assertEqual(lines, ["R1 a b 1k", ".end"])


class TestParseSpiceBasic(unittest.TestCase):
    def test_joins_continuations_and_strips_comments(self):
        netlist = [
            "* comment",
            "V1 in 0 PWL(0 0  1 1) ; inline comment",
            "+ (2 2) (3 3)",
            "R1 in out 1k",
            ".op",
            ".end",
        ]
        r = parse_spice(as_spice_text(netlist))

        v1 = next(c for c in r.components if c.name == "V1")

        self.assertIsNone(v1.value)
        self.assertTrue(any("PWL(" in t for t in v1.raw_params))
        self.assertTrue(any("(2" in t or "(2 2)" in t for t in v1.raw_params))

        r1 = next(c for c in r.components if c.name == "R1")
        self.assertEqual(r1.value, "1k")
        self.assertTrue(any(d.lower() == ".op" for d in r.directives))
        self.assertTrue(any(d.lower() == ".end" for d in r.directives))

    def test_ground_is_normalized(self):
        netlist = [
            "R1 gnd n1 1k",
            "R2 0 n1 1k",
            ".end",
        ]
        r = parse_spice(as_spice_text(netlist))
        r1 = next(c for c in r.components if c.name == "R1")
        r2 = next(c for c in r.components if c.name == "R2")
        self.assertEqual(r1.pins[0], "0")
        self.assertEqual(r2.pins[0], "0")

    def test_parses_params_key_value(self):
        netlist = [
            "M1 d g s b NMOS W=10u L=1u",
            ".end",
        ]
        r = parse_spice(as_spice_text(netlist))
        m1 = next(c for c in r.components if c.name == "M1")
        self.assertEqual(m1.ctype, "M")
        self.assertEqual(m1.model, "NMOS")
        self.assertEqual(m1.params.get("W"), "10u")
        self.assertEqual(m1.params.get("L"), "1u")

    def test_directives_models_includes_preserved(self):
        netlist = [
            ".title MyCircuit",
            ".include foo.lib",
            ".model NMOS NMOS (VTO=2)",
            ".tran 1n 10n",
            ".end",
        ]
        r = parse_spice(as_spice_text(netlist))
        self.assertEqual(r.title, "MyCircuit")
        self.assertTrue(any(x.lower().startswith(".include") for x in r.includes))
        self.assertTrue(any(x.lower().startswith(".model") for x in r.models))
        self.assertTrue(any(x.lower().startswith(".tran") for x in r.directives))


class TestParseSpiceFHXExpansion(unittest.TestCase):
    def test_expands_fhx_control_ports_when_vsource_known(self):
        netlist = [
            "V1 a b DC 1",
            "H1 out 0 V1 5",
            "F1 n1 0 V1 3",
            ".end",
        ]
        r = parse_spice(as_spice_text(netlist))

        h1 = next(c for c in r.components if c.name == "H1")
        f1 = next(c for c in r.components if c.name == "F1")

        # expanded to 4 pins: out+, out-, a, b
        self.assertEqual(h1.pins, ("out", "0", "a", "b"))
        self.assertEqual(h1.value, "5")
        self.assertEqual(h1.model, "V1")  # VCTRL stored in model

        self.assertEqual(f1.pins, ("n1", "0", "a", "b"))
        self.assertEqual(f1.value, "3")
        self.assertEqual(f1.model, "V1")

    def test_keeps_fh_classic_format_if_vsource_unknown(self):
        netlist = [
            "H1 out 0 VNOTFOUND 5",
            ".end",
        ]
        r = parse_spice(as_spice_text(netlist))
        h1 = next(c for c in r.components if c.name == "H1")
        # stays 2-pin version in parser output
        self.assertEqual(h1.pins, ("out", "0"))
        self.assertEqual(h1.model, "VNOTFOUND")

    def test_subckt_is_inlined_and_internal_nets_are_namespaced(self):
        netlist = [
            ".subckt INV IN OUT VDD 0",
            "M1 OUT IN VDD VDD PMOS W=1u",
            "M2 OUT IN 0 0 NMOS W=1u",
            ".ends",
            "XU1 a b vdd 0 INV",
            ".end"
        ]
        r = parse_spice("\n".join(netlist))
        self.assertTrue(any(c.ctype == "M" for c in r.components))
        mos = [c for c in r.components if c.ctype == "M"]
        all_pins = [p for c in mos for p in c.pins]
        self.assertIn("a", all_pins)


if __name__ == "__main__":
    unittest.main()
