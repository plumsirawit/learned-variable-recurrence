"""Reuse frozen E5 support and calibration rules for both E6 windows."""
from .control import start
from .scale_panel import roots
from .scale_eval import calibration, ranking
from .scale_generate import main as greedy

if __name__=='__main__':
    start()
    selected = calibration((192,704),'context-calibration.json',windowed=True)
    ranking(roots(),selected,'context-ranking.json')
    greedy('context-calibration.json')
