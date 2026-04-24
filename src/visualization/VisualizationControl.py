from src.visualization.ELK.CircuitModelForELK import build_circuit
from src.visualization.ELK.ELKExtractCoordinates import extract_layout
from src.visualization.ELK.ELKGraph import build_elk_graph
from src.visualization.ELK.ELKRunner import run_elk_layout
from src.visualization.SchemdrawRender import render_schemdraw
from src.visualization.VisualizationInterface import VisualizationInterface
from src.visualization.SpiceToGraphParser import parse_spice
from pathlib import Path
import uuid



class VisualizationControl(VisualizationInterface):

    def render_schematic(self, spice) -> tuple[Path, Path, Path] | None:
        """
        Executes the complete visualization pipeline for a SPICE netlist.

        Workflow:
        1. Parse SPICE source into structured components.
        2. Build an internal circuit model for ELK layout.
        3. Construct ELK graph representation.
        4. Run ELK automatic layout.
        5. Extract computed node coordinates and edge routes.
        6. Render schematic using Schemdraw.
        7. Export results as SVG, PNG, and PDF.

        Returns:
            Tuple with paths (svg, png, pdf) if successful,
            or None if no components were parsed.
        """

        parsed = parse_spice(spice)
        if not parsed.components:
            return None


        circuit = build_circuit(parsed)


        elk_in = build_elk_graph(circuit)


        elk_out = run_elk_layout(elk_in, elk_script_path="ELK/elk_layout.js", cwd="src/visualization")


        nodes_pos, edge_routes = extract_layout(elk_out)

        d = render_schemdraw(circuit, nodes_pos, edge_routes, scale=0.08)

        outdir = Path("data/artifacts")
        outdir.mkdir(parents=True, exist_ok=True)

        stem = uuid.uuid4().hex
        svg_path = outdir / f"{stem}.svg"
        png_path = outdir / f"{stem}.png"
        pdf_path = outdir / f"{stem}.pdf"

        # SVG
        d.save(str(svg_path))

        # PNG (dpi changes resolution of png)
        d.save(str(png_path), dpi=100)

        # PDF
        d.save(str(pdf_path))

        return svg_path, png_path, pdf_path
