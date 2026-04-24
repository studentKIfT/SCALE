import unittest

from src.visualization.SchemdrawRender import render_schemdraw
from src.visualization.ELK.CircuitModelForELK import Circuit, Device, Net, Pin
from src.visualization.ELK.ELKExtractCoordinates import NodePos, PortPos


class TestSchemdrawRenderSmoke(unittest.TestCase):
    def test_renders_minimal_resistor(self):
        # circuit: R1 between n1 and 0
        dev = Device(
            id="dev_R1",
            name="R1",
            ctype="R",
            value="1k",
            pins=[Pin(id="p1", net="n1"), Pin(id="p2", net="0")],
        )
        net_n1 = Net(id="net_n1", name="n1", is_ground=False, is_power=False, conns=[("dev_R1", "p1")])
        net_gnd = Net(id="net_0", name="0", is_ground=True, is_power=False, conns=[("dev_R1", "p2")])

        c = Circuit(devices=[dev], nets={"n1": net_n1, "0": net_gnd}, devices_by_id={"dev_R1": dev})

        # nodes_pos: device node + net nodes with port p1
        nodes_pos = {
            "dev_R1": NodePos(
                id="dev_R1", x=0, y=0, w=40, h=20,
                ports={
                    "dev_R1:p1": PortPos(id="dev_R1:p1", x=0, y=10, w=3, h=3),
                    "dev_R1:p2": PortPos(id="dev_R1:p2", x=37, y=10, w=3, h=3),
                }
            ),
            "net_0": NodePos(
                id="net_0", x=60, y=0, w=12, h=12,
                ports={"net_0:p1": PortPos(id="net_0:p1", x=0, y=0, w=3, h=3)}
            ),
            "net_n1": NodePos(
                id="net_n1", x=-20, y=0, w=12, h=12,
                ports={"net_n1:p1": PortPos(id="net_n1:p1", x=0, y=0, w=3, h=3)}
            ),
        }

        d = render_schemdraw(c, nodes_pos, edge_routes=[], scale=1.0, flip_y=False)
        # smoke check: returned object has save and isn't None
        self.assertIsNotNone(d)
        self.assertTrue(hasattr(d, "save"))


if __name__ == "__main__":
    unittest.main()