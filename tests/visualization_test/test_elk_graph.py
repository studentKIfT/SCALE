import unittest

from src.visualization.ELK.CircuitModelForELK import build_circuit
from src.visualization.ELK.ELKGraph import build_elk_graph
from src.visualization.SpiceToGraphParser import SpiceParseResult, SpiceComponent


class TestELKGraph(unittest.TestCase):
    def test_ground_rail_node_and_edges(self):
        parsed = SpiceParseResult(
            components=[
                SpiceComponent(name="R1", ctype="R", pins=("n1", "0"), value="1k"),
                SpiceComponent(name="V1", ctype="V", pins=("n1", "0"), value="5"),
            ]
        )
        circuit = build_circuit(parsed)
        g = build_elk_graph(circuit)

        self.assertIn("children", g)
        self.assertIn("edges", g)

        # there should be a ground rail node with id = net safe_id, i.e. net_0 or net_GND normalized
        ground_net = circuit.nets["0"]
        rail_node_id = ground_net.id
        self.assertTrue(any(ch["id"] == rail_node_id for ch in g["children"]))

        # edges should connect each device pin on ground net to rail port
        rail_port_id = f"{rail_node_id}:p1"
        targets = [e["targets"][0] for e in g["edges"]]
        self.assertIn(rail_port_id, targets)

    def test_non_ground_net_star_edges(self):
        parsed = SpiceParseResult(
            components=[
                SpiceComponent(name="R1", ctype="R", pins=("n1", "n2"), value="1k"),
                SpiceComponent(name="R2", ctype="R", pins=("n1", "n3"), value="2k"),
                SpiceComponent(name="R3", ctype="R", pins=("n1", "n4"), value="3k"),
            ]
        )
        circuit = build_circuit(parsed)
        g = build_elk_graph(circuit)

        # net n1 has 3 connections => star edges from first conn to the other 2
        n1 = circuit.nets["n1"]
        # edges have properties.net_id == n1.id
        edges_n1 = [e for e in g["edges"] if e.get("properties", {}).get("net_id") == n1.id]
        self.assertEqual(len(edges_n1), 2)


if __name__ == "__main__":
    unittest.main()