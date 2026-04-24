from abc import ABC, abstractmethod
from pathlib import Path
from typing import Tuple, Optional


class VisualizationInterface(ABC):
    """Abstract interface for schematic visualization backends."""

    @abstractmethod
    def render_schematic(self, spice) -> Optional[Tuple[Path, Path, Path]]:
        """
        Render schematic from SPICE code.

        Parameters
        ----------
        spice : SpiceCode
             LLM generated SPICE input.

        Returns
        -------
        Optional[Tuple[Path, Path, Path]]
            Paths to generated (svg, png, pdf) files.
            Returns None if rendering failed.
        """
        pass
