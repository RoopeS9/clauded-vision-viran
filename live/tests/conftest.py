import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
os.environ.setdefault("LIVE_USER", "judge")
os.environ.setdefault("LIVE_PASSWORD", "secret")
os.environ["REPLAY_SPEED"] = "0"
