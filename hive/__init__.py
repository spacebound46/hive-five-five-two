"""Hive: one paper-only engine for research and simulated trading.

Nothing in this package submits an exchange order or reads API keys.
"""

from hive.config import StrategyConfig, mae_config, manus_config

__version__ = "0.2.0"
__all__ = ["StrategyConfig", "mae_config", "manus_config", "__version__"]
