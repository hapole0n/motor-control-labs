"""DC drive: motor, H bridge, cascade control."""

from .drive import Config, Result, fixed_gains, run
from .motor import LAB5, LAB8, Motor
from .tune import Gains, tune

__version__ = "1.1.0"
__all__ = ["LAB5", "LAB8", "Config", "Gains", "Motor", "Result", "fixed_gains", "run", "tune"]
