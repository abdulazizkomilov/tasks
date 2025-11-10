# JSON Validator and Transformer

JSON ma'lumotlarini schema bo'yicha validatsiya qilish va CSV formatiga o'zgartirish uchun mo'ljallangan Python kutubxonasi.

## Xususiyatlar

- JSON ma'lumotlarini schema bo'yicha validatsiya qilish
- Nested (ichma-ich) tuzilmalarni qo'llab-quvvatlash (object va array)
- JSON ma'lumotlarini flat (tekis) formatga o'zgartirish
- CSV faylga export qilish imkoniyati
- To'liq xatoliklarni aniqlash va xabar berish

## Arxitektura

Loyiha quyidagi modullardan iborat:

### Asosiy Komponentlar

1. **models.py** - Ma'lumot modellari
   - `DataType` - Qo'llab-quvvatlanadigan ma'lumot turlari (STRING, INTEGER, FLOAT, BOOLEAN, ARRAY, OBJECT, NULL)
   - `SchemaProperty` - Schema property'larini tavsiflash uchun dataclass
   - `FlatRecord` - Flat formatdagi yozuvlar uchun dataclass

2. **errors.py** - Xatoliklar ierarxiyasi
   - `ValidationError` - Asosiy validatsiya xatosi
   - `TypeMismatchError` - Ma'lumot turi mos kelmaganda
   - `RequiredFieldMissingError` - Majburiy maydon yo'qligida
   - `NestedStructureError` - Nested struktura xatosi
   - `SchemaError` - Schema xatosi

3. **validators.py** - Tip validatorlari
   - `TypeValidator` - Abstract base class
   - `StringValidator` - String validatsiyasi
   - `IntegerValidator` - Integer validatsiyasi (boolean ni istisno qiladi)
   - `FloatValidator` - Float validatsiyasi (int va float qabul qiladi)
   - `BooleanValidator` - Boolean validatsiyasi
   - `NullValidator` - Null validatsiyasi

4. **json_validator.py** - Asosiy validatsiya va transformatsiya logikasi
   - `ValidatorFactory` - Validator yaratuvchi factory pattern
   - `JSONValidator` - JSON validatsiya qilish
   - `JSONFlattener` - Nested JSON ni flat formatga o'zgartirish
   - `CSVConverter` - Flat ma'lumotlarni CSV ga o'zgartirish
   - `JSONValidatorAndTransformer` - Barcha operatsiyalarni birlashtiruvchi orchestrator

## Foydalanish

### Oddiy Misol

```python
from json_validator import *

# Schema yaratish
schema = {
    "id": SchemaProperty("id", DataType.INTEGER, required=True),
    "name": SchemaProperty("name", DataType.STRING, required=True),
    "email": SchemaProperty("email", DataType.STRING, required=True)
}

# Ma'lumotlar
data = {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com"
}

# Validatsiya va transformatsiya
transformer = JSONValidatorAndTransformer()
result = transformer.validate_and_transform(data, schema)

# Natijalarni ko'rish
print(f"Valid: {result['valid']}")
print(f"CSV:\n{result['csv_content']}")
```

### Nested Strukturalar Bilan

```python
schema = {
    "id": SchemaProperty("id", DataType.INTEGER, required=True),
    "name": SchemaProperty("name", DataType.STRING, required=True),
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
    )
}

data = {
    "id": 1,
    "name": "John Doe",
    "address": {
        "street": "123 Main St",
        "city": "New York",
        "zip": "10001"
    },
    "tags": ["python", "developer"]
}

transformer = JSONValidatorAndTransformer()
result = transformer.validate_and_transform(data, schema)
```

### CSV Faylga Saqlash

```python
from pathlib import Path

result = transformer.validate_and_transform(
    data,
    schema,
    output_csv_path=Path("output.csv")
)
```

### Ro'yxat Ma'lumotlarni Qayta Ishlash

```python
data_list = [
    {"id": 1, "name": "John", "email": "john@example.com"},
    {"id": 2, "name": "Jane", "email": "jane@example.com"}
]

result = transformer.validate_and_transform(data_list, schema)
```

## Validatsiya Xususiyatlari

### Qo'llab-quvvatlanadigan Ma'lumot Turlari

- `STRING` - Matn ma'lumotlari
- `INTEGER` - Butun sonlar (bool istisno)
- `FLOAT` - O'nlik kasrlar (int va float qabul qiladi)
- `BOOLEAN` - Mantiqiy qiymatlar (True/False)
- `ARRAY` - Massivlar
- `OBJECT` - Nested obyektlar
- `NULL` - Null qiymat

### SchemaProperty Parametrlari

- `name` - Property nomi (majburiy)
- `type_` - Ma'lumot turi (majburiy)
- `required` - Majburiy maydon ekanligini belgilaydi (default: False)
- `default` - Default qiymat (ixtiyoriy)
- `properties` - OBJECT turi uchun ichki property'lar (OBJECT uchun majburiy)
- `items_schema` - ARRAY turi uchun element schemasi (ARRAY uchun majburiy)
- `flatten_prefix` - Flat formatda prefix (ixtiyoriy)

### Xatoliklarni Qayta Ishlash

```python
result = transformer.validate_and_transform(invalid_data, schema)

if not result['valid']:
    print("Validatsiya xatolari:")
    for error in result['errors']:
        print(f"  - {error}")
```

## Flattening Logikasi

Nested strukturalar quyidagicha flat formatga o'zgartiriladi:

**Nested Object:**
```python
# Input
{"address": {"city": "New York", "zip": "10001"}}

# Output (CSV columns)
address.city, address.zip
New York, 10001
```

**Array of Primitives:**
```python
# Input
{"tags": ["python", "developer"]}

# Output (CSV column)
tags
"[\"python\", \"developer\"]"
```

**Array of Objects:**
```python
# Input
{"items": [{"name": "A"}, {"name": "B"}]}

# Output (CSV columns)
items[0].name, items[1].name
A, B
```

## Ishga Tushirish

```bash
# Asosiy test faylini ishga tushirish
python main.py
```

## Chiqish Formati

`validate_and_transform` metodi quyidagi dictionary qaytaradi:

```python
{
    "valid": bool,              # Validatsiya muvaffaqiyatlimi
    "errors": List[str],        # Xatoliklar ro'yxati
    "csv_content": str,         # CSV mazmuni (agar valid bo'lsa)
    "records": List[FlatRecord] # Flat yozuvlar (agar valid bo'lsa)
}
```

## Talablar

- Python 3.7+
- Standart kutubxona modullari (csv, json, io, pathlib, typing, enum, dataclasses, abc)

## Arxitektura Tamoyillari

1. **Separation of Concerns** - Har bir modul o'z mas'uliyatiga ega
2. **Factory Pattern** - ValidatorFactory validatorlarni yaratish uchun
3. **Strategy Pattern** - Har bir tip uchun alohida validator
4. **Single Responsibility** - Har bir klass bitta vazifani bajaradi
5. **Open/Closed Principle** - Yangi validatorlar qo'shish oson

## Misol Chiqish

```
id,name,email,age,address.street,address.city,address.zip,tags,scores
1,John Doe,john@example.com,30,123 Main St,New York,10001,"[""python"", ""developer""]","[95.5, 87.3, 92.1]"
2,Jane Smith,jane@example.com,,,San Francisco,,,"[""data"", ""science""]",
```
