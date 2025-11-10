from abc import ABC, abstractmethod
from typing import Any

from errors import TypeMismatchError
from models import SchemaProperty


class TypeValidator(ABC):
    """Abstract base for type validators"""

    @abstractmethod
    def validate(self, value: Any, property_schema: SchemaProperty, path: str) -> Any:
        """Validate and return the value if valid"""
        pass


class StringValidator(TypeValidator):
    """Validates string types"""

    def validate(self, value: Any, property_schema: SchemaProperty, path: str) -> str:
        if not isinstance(value, str):
            raise TypeMismatchError(
                f"Expected string, got {type(value).__name__}",
                path
            )
        return value


class IntegerValidator(TypeValidator):
    """Validates integer types"""

    def validate(self, value: Any, property_schema: SchemaProperty, path: str) -> int:
        if not isinstance(value, int) or isinstance(value, bool):
            raise TypeMismatchError(
                f"Expected integer, got {type(value).__name__}",
                path
            )
        return value


class FloatValidator(TypeValidator):
    """Validates float types"""

    def validate(self, value: Any, property_schema: SchemaProperty, path: str) -> float:
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            raise TypeMismatchError(
                f"Expected float, got {type(value).__name__}",
                path
            )
        return float(value)


class BooleanValidator(TypeValidator):
    """Validates boolean types"""

    def validate(self, value: Any, property_schema: SchemaProperty, path: str) -> bool:
        if not isinstance(value, bool):
            raise TypeMismatchError(
                f"Expected boolean, got {type(value).__name__}",
                path
            )
        return value


class NullValidator(TypeValidator):
    """Validates null/None types"""

    def validate(self, value: Any, property_schema: SchemaProperty, path: str) -> None:
        if value is not None:
            raise TypeMismatchError(
                f"Expected null, got {type(value).__name__}",
                path
            )
        return None
