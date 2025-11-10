
class ValidationError(Exception):
    """Base validation error"""
    def __init__(self, message: str, path: str = "root"):
        self.message = message
        self.path = path
        super().__init__(f"Validation error at '{path}': {message}")


class TypeMismatchError(ValidationError):
    """Raised when data type doesn't match schema"""
    pass


class RequiredFieldMissingError(ValidationError):
    """Raised when required field is missing"""
    pass


class NestedStructureError(ValidationError):
    """Raised when nested structure is invalid"""
    pass


class SchemaError(ValidationError):
    """Raised when schema itself is invalid"""
    pass
