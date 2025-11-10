from json_validator import *

schema = {"id": SchemaProperty("id", DataType.INTEGER, required=True)}
transformer = JSONValidatorAndTransformer()
result = transformer.validate_and_transform({"id": 1}, schema)
print(result['csv_content'])


schema = {
    "id": SchemaProperty("id", DataType.INTEGER, required=True),
    "name": SchemaProperty("name", DataType.STRING, required=True),
    "email": SchemaProperty("email", DataType.STRING, required=True),
    "age": SchemaProperty("age", DataType.INTEGER, required=False),
    "address": SchemaProperty(
        "address",
        DataType.OBJECT,
        required=False,
        properties={
            "street": SchemaProperty("street", DataType.STRING, required=False),
            "city": SchemaProperty("city", DataType.STRING, required=False),
            "zip": SchemaProperty("zip", DataType.STRING, required=False),
        }
    ),
    "tags": SchemaProperty(
        "tags",
        DataType.ARRAY,
        required=False,
        items_schema=SchemaProperty("tag", DataType.STRING)
    ),
    "scores": SchemaProperty(
        "scores",
        DataType.ARRAY,
        required=False,
        items_schema=SchemaProperty("score", DataType.FLOAT)
    )
}

valid_data = [
    {
        "id": 1,
        "name": "John Doe",
        "email": "john@example.com",
        "age": 30,
        "address": {
            "street": "123 Main St",
            "city": "New York",
            "zip": "10001"
        },
        "tags": ["python", "developer"],
        "scores": [95.5, 87.3, 92.1]
    },
    {
        "id": 2,
        "name": "Jane Smith",
        "email": "jane@example.com",
        "address": {
            "city": "San Francisco"
        },
        "tags": ["data", "science"]
    }
]


transformer = JSONValidatorAndTransformer()
result = transformer.validate_and_transform(valid_data, schema)
print(result['csv_content'])


invalid_data = [
    {
        "id": "not_an_int",
        "name": "Bob",
        "email": "bob@example.com"
    }
]

print("=" * 70)
print("VALID DATA TRANSFORMATION")
print("=" * 70)

transformer = JSONValidatorAndTransformer()
result = transformer.validate_and_transform(
    valid_data,
    schema,
    output_csv_path=Path("output_valid.csv")
)

print(f"Valid: {result['valid']}")
print(f"Errors: {result['errors']}")
print("\nCSV Output:")
print(result['csv_content'])


print("\n" + "=" * 70)
print("INVALID DATA VALIDATION")
print("=" * 70)

result = transformer.validate_and_transform(invalid_data, schema)
print(f"Valid: {result['valid']}")
print(f"Errors:")
for error in result['errors']:
    print(f"  - {error}")

print("\n" + "=" * 70)
print("MISSING REQUIRED FIELD")
print("=" * 70)

invalid_data2 = [
    {
        "id": 3,
        "email": "charlie@example.com"
    }
]

result = transformer.validate_and_transform(invalid_data2, schema)
print(f"Valid: {result['valid']}")
print(f"Errors:")
for error in result['errors']:
    print(f"  - {error}")
