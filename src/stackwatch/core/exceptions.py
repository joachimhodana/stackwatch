"""Domain exceptions."""


class StackwatchError(Exception):
    """Base error for Stackwatch."""


class ConfigError(StackwatchError):
    """Invalid or missing configuration."""


class PluginNotFoundError(StackwatchError):
    """No plugin registered for the given id."""
