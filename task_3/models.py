from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Union, Tuple
from enum import Enum


from errors import SchemaError



class DataType(Enum):
    """Supported data types in schema"""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"
    NULL = "null"


@dataclass
class SchemaProperty:
    """Represents a single schema property"""
    name: str
    type_: DataType
    required: bool = False
    default: Optional[Any] = None
    properties: Optional[Dict[str, 'SchemaProperty']] = None
    items_schema: Optional['SchemaProperty'] = None
    flatten_prefix: Optional[str] = None

    def __post_init__(self):
        """Validate property configuration"""
        if self.type_ in (DataType.OBJECT, DataType.ARRAY):
            if self.type_ == DataType.OBJECT and not self.properties:
                raise SchemaError(
                    f"Object property '{self.name}' must have 'properties' defined"
                )
            if self.type_ == DataType.ARRAY and not self.items_schema:
                raise SchemaError(
                    f"Array property '{self.name}' must have 'items_schema' defined"
                )


@dataclass
class FlatRecord:
    """Represents a flattened record ready for CSV"""
    data: Dict[str, Any]
    row_index: int
