import os
import unittest
from unittest.mock import patch, Mock
from tempfile import TemporaryDirectory

from src.visualization.VisualizationControl import VisualizationControl


class TestVisualizationControl(unittest.TestCase):
    @patch("src.visualization.VisualizationControl.uuid.uuid4")
    @patch("src.visualization.VisualizationControl.render_schemdraw")
    @patch("src.visualization.VisualizationControl.extract_layout")
    @patch("src.visualization.VisualizationControl.run_elk_layout")
    @patch("src.visualization.VisualizationControl.build_elk_graph")
    @patch("src.visualization.VisualizationControl.build_circuit")
    @patch("src.visualization.VisualizationControl.parse_spice")
    def test_returns_three_paths_and_saves(
        self,
        m_parse,
        m_build_circuit,
        m_build_graph,
        m_run_elk,
        m_extract,
        m_render,
        m_uuid,
    ):
        # parse_spice must return object with .components
        m_parse.return_value = Mock(components=[Mock()])

        # pipeline mocks
        m_build_circuit.return_value = Mock()
        m_build_graph.return_value = {"id": "root"}
        m_run_elk.return_value = {"children": [], "edges": []}
        m_extract.return_value = ({}, [])

        drawing = Mock()
        m_render.return_value = drawing

        m_uuid.return_value = Mock(hex="abc123")

        vc = VisualizationControl()

        with TemporaryDirectory() as td:
            old = os.getcwd()
            os.chdir(td)
            try:
                paths = vc.render_schematic("R1 a b 1k\n.end\n")
            finally:
                os.chdir(old)

        self.assertIsNotNone(paths)
        svg, png, pdf = paths
        self.assertTrue(str(svg).endswith("abc123.svg"))
        self.assertTrue(str(png).endswith("abc123.png"))
        self.assertTrue(str(pdf).endswith("abc123.pdf"))

        # ensure save called for all
        self.assertEqual(drawing.save.call_count, 3)

    @patch("src.visualization.VisualizationControl.parse_spice")
    def test_returns_none_if_no_components(self, m_parse):
        m_parse.return_value = Mock(components=[])
        vc = VisualizationControl()
        self.assertIsNone(vc.render_schematic("*. empty"))


if __name__ == "__main__":
    unittest.main()
