import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from sensor_worker import build_packet, parse_packet

assert parse_packet(build_packet(10, 2048, 1)) == (10, 2048, 1)
assert parse_packet("$PEND,10,2048,1*00") is None
print("Tests passed")