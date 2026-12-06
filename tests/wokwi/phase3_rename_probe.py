"""Run on Wokwi with mpremote to check rename over an existing target."""
import os

SOURCE = "/phase3-rename.tmp"
TARGET = "/phase3-rename-target.json"

for path in (SOURCE, TARGET):
    try:
        os.remove(path)
    except OSError:
        pass

with open(SOURCE, "w") as handle:
    handle.write("new")
with open(TARGET, "w") as handle:
    handle.write("old")

try:
    os.rename(SOURCE, TARGET)
    print("DIRECT_RENAME=REPLACED")
except OSError as exc:
    print("DIRECT_RENAME=REJECTED", exc)
    os.remove(TARGET)
    os.rename(SOURCE, TARGET)
    print("FALLBACK_RENAME=OK")

with open(TARGET, "r") as handle:
    print("RENAME_TARGET_CONTENTS=" + handle.read())

os.remove(TARGET)
import machine
machine.reset()
