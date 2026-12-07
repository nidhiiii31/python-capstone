"""Custom exceptions so every failure mode is handled explicitly."""


class TrackerError(Exception):
    """Base class for all application errors."""


class ValidationError(TrackerError):
    """Raised when user supplied data breaks a field rule."""


class TaskNotFoundError(TrackerError):
    """Raised when a task id does not exist."""


class StorageError(TrackerError):
    """Raised when the data file cannot be read or written."""
