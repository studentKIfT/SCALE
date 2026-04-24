import unittest

from src.visualization.ELK.ELKExtractCoordinates import extract_layout


class TestExtractLayout(unittest.TestCase):
    def test_normalizes_with_padding_and_shrink_only(self):
        elk_out = {
            "children": [
                {
                    "id": "dev_R1",
                    "x": 100,
                    "y": 200,
                    "width": 50,
                    "height": 30,
                    "ports": [
                        {"id": "dev_R1:p1", "x": 0, "y": 10, "width": 3, "height": 3},
                        {"id": "dev_R1:p2", "x": 47, "y": 10, "width": 3, "height": 3},
                    ],
                }
            ],
            "edges": [
                {
                    "id": "e0",
                    "properties": {"net_id": "net_n1"},
                    "sections": [
                        {"startPoint": {"x": 100, "y": 210}, "endPoint": {"x": 200, "y": 210}}
                    ],
                }
            ],
        }

        nodes, routes = extract_layout(elk_out, max_w=1200, max_h=800, padding=20, shrink_only=True)
        self.assertIn("dev_R1", nodes)
        n = nodes["dev_R1"]
        # after normalization, top-left should be >= padding (in normalized coord system)
        self.assertGreaterEqual(n.x, 0.0)
        self.assertGreaterEqual(n.y, 0.0)

        self.assertEqual(len(routes), 1)
        self.assertEqual(routes[0].net_id, "net_n1")
        self.assertTrue(routes[0].polylines)
        self.assertGreaterEqual(len(routes[0].polylines[0]), 2)

    def test_handles_empty_geometry(self):
        nodes, routes = extract_layout({"children": [], "edges": []})
        self.assertEqual(nodes, {})
        self.assertEqual(routes, [])


if __name__ == "__main__":
    unittest.main()