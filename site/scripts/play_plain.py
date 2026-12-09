"""Play a recorded test from work/game-orig: the same engine build, but a game folder without
the mod's UHD\ art, so every picture and font is the game's own, stretched to the screen.

    python site/scripts/play_plain.py <test> [autotest play options]
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "engine", "autotest"))
import autotest  # noqa: E402

autotest.GAME = os.path.join(ROOT, "work", "game-orig")
sys.argv = [sys.argv[0], "play"] + sys.argv[1:]
autotest.main()
