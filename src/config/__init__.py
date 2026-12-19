"""Usage:  app.config.from_object(get_config())   # picks the class from PAMO_ENV (default: development)"""
import os

from .config import (BaseConfig, DevelopmentConfig, TestingConfig, ProductionConfig,
                     ConfigError)

CONFIGS = {
    "development": DevelopmentConfig,
    "testing": TestingConfig,
    "production": ProductionConfig,
}


def get_config(name=None, env=None):
    e = os.environ if env is None else env
    key = (name or e.get("PAMO_ENV") or "development").lower()
    if key not in CONFIGS:
        raise ConfigError(f"Unknown PAMO_ENV '{key}'. Use one of {sorted(CONFIGS)}.")
    return CONFIGS[key](env).validate()


__all__ = ["get_config", "ConfigError", "BaseConfig",
           "DevelopmentConfig", "TestingConfig", "ProductionConfig"]