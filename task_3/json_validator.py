import csv
import json

from io import StringIO
from pathlib import Path
from typing import Any, Dict, List, Optional, Union, Tuple

from models import SchemaProperty, DataType, FlatRecord
from errors import ValidationError, TypeMismatchError, RequiredFieldMissingError, SchemaError
from validators import TypeValidator, StringValidator, IntegerValidator, FloatValidator, BooleanValidator, NullValidator


class ValidatorFactory:
    """Factory for creating appropriate validators"""

    _validators: Dict[DataType, TypeValidator] = {
        DataType.STRING: StringValidator(),
        DataType.INTEGER: IntegerValidator(),
        DataType.FLOAT: FloatValidator(),
        DataType.BOOLEAN: BooleanValidator(),
        DataType.NULL: NullValidator(),
    }

    @classmethod
    def get_validator(cls, data_type: DataType) -> TypeValidator:
        """Get validator for data type"""
        if data_type not in cls._validators:
            raise SchemaError(f"No validator found for type {data_type}")
        return cls._validators[data_type]


class JSONValidator:
    """Validates JSON data against a schema"""

    def __init__(self):
        self.validation_errors: List[ValidationError] = []

    def validate(
        self,
        data: Dict[str, Any],
        schema: Dict[str, SchemaProperty],
        fail_fast: bool = False
    ) -> Tuple[bool, List[ValidationError]]:
        """
        Validate JSON data against schema
        
        Args:
            data: JSON data to validate
            schema: Schema properties
            fail_fast: Stop on first error if True
            
        Returns:
            Tuple of (is_valid, errors)
        """
        self.validation_errors = []

        try:
            self._validate_object(data, schema, "root", fail_fast)
        except ValidationError as e:
            self.validation_errors.append(e)
            if fail_fast:
                return False, self.validation_errors

        return len(self.validation_errors) == 0, self.validation_errors

    def _validate_object(
        self,
        obj: Dict[str, Any],
        schema: Dict[str, SchemaProperty],
        path: str,
        fail_fast: bool
    ) -> None:
        """Recursively validate object"""
        if not isinstance(obj, dict):
            raise TypeMismatchError(
                f"Expected object/dict, got {type(obj).__name__}",
                path
            )

        for prop_name, prop_schema in schema.items():
            field_path = f"{path}.{prop_name}"

            if prop_name not in obj:
                if prop_schema.required:
                    error = RequiredFieldMissingError(
                        f"Required field '{prop_name}' is missing",
                        field_path
                    )
                    self.validation_errors.append(error)
                    if fail_fast:
                        raise error
                continue

            value = obj[prop_name]

            try:
                self._validate_value(value, prop_schema, field_path, fail_fast)
            except ValidationError as e:
                self.validation_errors.append(e)
                if fail_fast:
                    raise

    def _validate_value(
        self,
        value: Any,
        prop_schema: SchemaProperty,
        path: str,
        fail_fast: bool
    ) -> None:
        """Validate a single value based on its schema"""
        if value is None:
            if prop_schema.required:
                raise TypeMismatchError(f"Null value not allowed", path)
            return

        if prop_schema.type_ == DataType.OBJECT:
            self._validate_object(value, prop_schema.properties, path, fail_fast)
        elif prop_schema.type_ == DataType.ARRAY:
            self._validate_array(value, prop_schema, path, fail_fast)
        else:
            validator = ValidatorFactory.get_validator(prop_schema.type_)
            validator.validate(value, prop_schema, path)

    def _validate_array(
        self,
        arr: Any,
        prop_schema: SchemaProperty,
        path: str,
        fail_fast: bool
    ) -> None:
        """Recursively validate array elements"""
        if not isinstance(arr, list):
            raise TypeMismatchError(
                f"Expected array, got {type(arr).__name__}",
                path
            )

        for idx, item in enumerate(arr):
            item_path = f"{path}[{idx}]"
            try:
                self._validate_value(item, prop_schema.items_schema, item_path, fail_fast)
            except ValidationError as e:
                self.validation_errors.append(e)
                if fail_fast:
                    raise


class JSONFlattener:
    """Transforms nested JSON into flat records"""

    def __init__(self, separator: str = "."):
        self.separator = separator
        self.flat_records: List[FlatRecord] = []

    def flatten(
        self,
        data: Union[Dict[str, Any], List[Dict[str, Any]]]
    ) -> List[FlatRecord]:
        """
        Flatten JSON data into records
        
        Args:
            data: JSON data (dict or list of dicts)
            
        Returns:
            List of FlatRecord objects
        """
        self.flat_records = []

        if isinstance(data, dict):
            data = [data]

        for row_idx, item in enumerate(data):
            flat_item = {}
            self._flatten_recursive(item, "", flat_item)
            self.flat_records.append(FlatRecord(flat_item, row_idx))

        return self.flat_records

    def _flatten_recursive(
        self,
        obj: Any,
        prefix: str,
        result: Dict[str, Any]
    ) -> None:
        """Recursively flatten nested structures"""
        if isinstance(obj, dict):
            for key, value in obj.items():
                new_key = f"{prefix}{self.separator}{key}" if prefix else key
                self._flatten_recursive(value, new_key, result)

        elif isinstance(obj, list):
            if not obj:
                if prefix:
                    result[prefix] = ""
            elif isinstance(obj[0], dict):
                for idx, item in enumerate(obj):
                    new_prefix = f"{prefix}[{idx}]"
                    self._flatten_recursive(item, new_prefix, result)
            else:
                result[prefix] = json.dumps(obj)

        else:
            if prefix:
                result[prefix] = obj


class CSVConverter:
    """Converts flat records to CSV format"""

    @staticmethod
    def to_csv(records: List[FlatRecord], output_path: Optional[Path] = None) -> str:
        """
        Convert flat records to CSV
        
        Args:
            records: List of FlatRecord objects
            output_path: Optional file path to write CSV
            
        Returns:
            CSV as string
        """
        if not records:
            return ""

        fieldnames = set()
        for record in records:
            fieldnames.update(record.data.keys())

        fieldnames = sorted(list(fieldnames))

        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()

        for record in records:
            writer.writerow(record.data)

        csv_content = output.getvalue()

        if output_path:
            output_path.write_text(csv_content)

        return csv_content


class JSONValidatorAndTransformer:
    """
    Main orchestrator combining validation and transformation
    Provides simple interface while managing complex operations
    """

    def __init__(self):
        self.validator = JSONValidator()
        self.flattener = JSONFlattener()
        self.last_validation_errors: List[ValidationError] = []

    def validate_and_transform(
        self,
        json_data: Union[str, Dict[str, Any], List[Dict[str, Any]]],
        schema: Dict[str, SchemaProperty],
        fail_fast: bool = False,
        output_csv_path: Optional[Path] = None
    ) -> Dict[str, Any]:
        """
        Validate JSON data and transform to CSV
        
        Args:
            json_data: JSON data as string, dict, or list of dicts
            schema: Schema properties
            fail_fast: Stop validation on first error
            output_csv_path: Optional path to save CSV file
            
        Returns:
            Dict with keys: valid, errors, csv_content, records
        """
        if isinstance(json_data, str):
            try:
                json_data = json.loads(json_data)
            except json.JSONDecodeError as e:
                return {
                    "valid": False,
                    "errors": [str(e)],
                    "csv_content": None,
                    "records": None
                }

        if isinstance(json_data, dict):
            json_data = [json_data]

        all_valid = True
        for idx, record in enumerate(json_data):
            is_valid, errors = self.validator.validate(record, schema, fail_fast)
            if not is_valid:
                all_valid = False
                self.last_validation_errors.extend(errors)
                if fail_fast:
                    break

        if not all_valid:
            return {
                "valid": False,
                "errors": [str(e) for e in self.last_validation_errors],
                "csv_content": None,
                "records": None
            }

        records = self.flattener.flatten(json_data)

        csv_content = CSVConverter.to_csv(records, output_csv_path)

        return {
            "valid": True,
            "errors": [],
            "csv_content": csv_content,
            "records": records
        }
