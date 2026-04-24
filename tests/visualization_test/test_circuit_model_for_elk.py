import unittest

from src.visualization.ELK.CircuitModelForELK import (
    safe_id,
    is_ground_net,
    is_power_net,
    build_circuit,
)
from src.visualization.SpiceToGraphParser import SpiceParseResult, SpiceComponent


class TestHelpers(unittest.TestCase):
    def test_safe_id_sanitizes(self):
        self.assertEqual(safe_id("dev_", "R1"), "dev_R1")
        self.assertEqual(safe_id("net_", "VDD+1"), "net_VDD_1")

    def test_is_ground_net(self):
        self.assertTrue(is_ground_net("0"))
        self.assertTrue(is_ground_net("GND"))
        self.assertTrue(is_ground_net("AGND"))
        self.assertFalse(is_ground_net("VDD"))

    def test_is_power_net(self):
        self.assertTrue(is_power_net("VDD"))
        self.assertTrue(is_power_net("vcc"))
        self.assertFalse(is_power_net("n1"))


class TestBuildCircuit(unittest.TestCase):
    def test_roles_and_sides_for_transactors(self):
        parsed = SpiceParseResult(
            components=[
                SpiceComponent(
                    name="E1",
                    ctype="E",
                    pins=("outp", "outn", "inp", "inn"),
                    value="2",
                    model=None,
                )
            ]
        )
        c = build_circuit(parsed)
        self.assertEqual(len(c.devices), 1)
        dev = c.devices[0]
        self.assertEqual(dev.ctype.upper(), "E")
        # roles should be OUT+, OUT-, IN+, IN-
        self.assertEqual([p.role for p in dev.pins], ["OUT+", "OUT-", "IN+", "IN-"])
        # sides should be EAST,EAST,WEST,WEST
        self.assertEqual([p.side for p in dev.pins], ["EAST", "EAST", "WEST", "WEST"])

    def test_two_terminal_roles(self):
        parsed = SpiceParseResult(
            components=[SpiceComponent(name="R1", ctype="R", pins=("a", "b"), value="1k")]
        )
        c = build_circuit(parsed)
        dev = c.devices[0]
        self.assertEqual([p.role for p in dev.pins], ["1", "2"])

    def test_net_connections_created(self):
        parsed = SpiceParseResult(
            components=[
                SpiceComponent(name="R1", ctype="R", pins=("a", "b"), value="1k"),
                SpiceComponent(name="R2", ctype="R", pins=("b", "0"), value="2k"),
            ]
        )
        c = build_circuit(parsed)
        self.assertIn("b", c.nets)
        self.assertIn("0", c.nets)
        self.assertTrue(c.nets["0"].is_ground)
        self.assertEqual(len(c.nets["b"].conns), 2)


if __name__ == "__main__":
    unittest.main()