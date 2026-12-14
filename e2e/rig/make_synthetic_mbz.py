"""Write SYNTHETIC .mbz files (the converter's own test fixture) for the browser upload test. Not real Moodle backups."""
import sys

sys.path.insert(0, "/srv/datasets_tools")
from moodle_converter.tests import fixtures as fx

out = sys.argv[1]
open(f"{out}/synthetic-course.mbz", "wb").write(fx.mbz(fx.synthetic_course()))
open(f"{out}/not-a-backup.mbz", "wb").write(b"this is not an archive")
open(f"{out}/wrong-type.zip", "wb").write(b"PK\x03\x04")
print("wrote synthetic fixtures to", out)
