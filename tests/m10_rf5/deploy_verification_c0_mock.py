"""Mock USB only; consume the actual C0 input stream from deployment wrapper."""
import importlib.util
from pathlib import Path
path=Path(__file__).with_name('mock_io.py');spec=importlib.util.spec_from_file_location('rf5_existing_mock',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class IO(m.IO):
 def prompt(self,text):return input(text)
