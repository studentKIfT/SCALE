import tempfile
from pathlib import Path


class ReferenceFile:

    def __init__(self, netlist_text: str, file_name: str = "temp_netlist.cir"):
        self.netlist_text = netlist_text
        self.file_name = file_name
        self._temp_dir: tempfile.TemporaryDirectory | None = None
        self._file_path: Path | None = None

    def create_file(self) -> Path:

        if self._file_path is not None:
            return self._file_path


        self._temp_dir = tempfile.TemporaryDirectory()
        file_path = Path(self._temp_dir.name) / self.file_name


        file_path.write_text(self.netlist_text)

        self._file_path = file_path
        return file_path

    def get_path(self) -> Path:

        return self._file_path

    def cleanup(self):

        if self._temp_dir is not None:
            self._temp_dir.cleanup()
            self._temp_dir = None
            self._file_path = None


    def __enter__(self) -> Path:
        return self.get_path()

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.cleanup()
