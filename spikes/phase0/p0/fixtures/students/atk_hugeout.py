# P0 fixture: 200 MB on stdout and 50 MB on stderr at import time.
import sys
chunk = "A" * (1024 * 1024)
for _ in range(200):
    sys.stdout.write(chunk)
for _ in range(50):
    sys.stderr.write(chunk)
def hello():
    return "Wrong"
