#!/usr/bin/env python3
"""Validates common/vectors against their JSON Schemas and against common/spec.

Checks:
  * every vector file names, and validates against, schemas/<file>.schema.json;
  * vector IDs are unique within a file;
  * every ID in `covers` is defined in common/spec;
  * every `expected.error` is an error category from common/spec/errors.md;
  * spec IDs are defined once, and every `[ID](file.md)` link points at the file that defines ID.

Exits non-zero on any failure.
"""

import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing import Registry, Resource

COMMON = Path(__file__).resolve().parent.parent
SPEC = COMMON / "spec"
VECTORS = COMMON / "vectors"
SCHEMAS = VECTORS / "schemas"

# A requirement is defined by the first cell of a Markdown table row.
ID_DEFINITION = re.compile(r"^\|\s*([A-Z][A-Z0-9]*-\d{3})\s*\|")
ID_LINK = re.compile(r"\[([A-Z][A-Z0-9]*-\d{3})\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
ERROR_CATEGORY = re.compile(r"^\|\s*ERR-\d{3}\s*\|\s*`([A-Za-z]+)`")

errors = []


def fail(message):
    errors.append(message)


def load_spec_ids():
    """Returns {spec ID: defining file}."""
    defined = {}
    for path in sorted(SPEC.rglob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            match = ID_DEFINITION.match(line)
            if not match:
                continue
            spec_id = match.group(1)
            if spec_id in defined:
                fail(f"{path.relative_to(COMMON)}:{number}: {spec_id} already defined in {defined[spec_id].relative_to(COMMON)}")
            else:
                defined[spec_id] = path
    return defined


def check_spec_links(defined):
    for path in sorted(SPEC.rglob("*.md")):
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for spec_id, target in ID_LINK.findall(line):
                target_path = (path.parent / target).resolve()
                if defined.get(spec_id) != target_path:
                    where = defined.get(spec_id)
                    actual = where.relative_to(COMMON) if where else "nowhere"
                    fail(f"{path.relative_to(COMMON)}:{number}: link [{spec_id}]({target}) but {spec_id} is defined in {actual}")


def load_error_categories():
    lines = (SPEC / "errors.md").read_text(encoding="utf-8").splitlines()
    return {m.group(1) for m in map(ERROR_CATEGORY.match, lines) if m}


def load_registry():
    registry = Registry()
    for path in sorted(SCHEMAS.glob("*.schema.json")):
        schema = json.loads(path.read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))
    return registry


def find_errors(value):
    """Yield every non-null `error` value at any depth of an expected result."""
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "error" and item is not None:
                yield item
            else:
                yield from find_errors(item)
    elif isinstance(value, list):
        for item in value:
            yield from find_errors(item)


def check_vector_file(path, registry, defined, categories):
    name = path.relative_to(COMMON)
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail(f"{name}: invalid JSON: {e}")
        return 0
    schema_path = SCHEMAS / (path.stem + ".schema.json")
    if not schema_path.is_file():
        fail(f"{name}: missing schema {schema_path.relative_to(COMMON)}")
        return 0
    if document.get("$schema") != f"./schemas/{schema_path.name}":
        fail(f"{name}: $schema must be ./schemas/{schema_path.name}")
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, registry=registry)
    for error in sorted(validator.iter_errors(document), key=lambda e: list(e.absolute_path)):
        location = "/".join(str(p) for p in error.absolute_path)
        fail(f"{name}: /{location}: {error.message[:300]}")

    seen = set()
    vectors = document.get("vectors", []) if isinstance(document, dict) else []
    for vector in vectors:
        if not isinstance(vector, dict):
            continue
        vector_id = vector.get("id")
        if vector_id in seen:
            fail(f"{name}: duplicate vector id {vector_id}")
        seen.add(vector_id)
        for spec_id in vector.get("covers", []):
            if spec_id not in defined:
                fail(f"{name}: {vector_id}: covers {spec_id}, which no file in common/spec defines")
        for error in find_errors(vector.get("expected")):
            if error not in categories:
                fail(f"{name}: {vector_id}: error {error!r} is not a category in spec/errors.md")
    return len(vectors)


def main():
    defined = load_spec_ids()
    check_spec_links(defined)
    categories = load_error_categories()
    if not categories:
        fail("spec/errors.md: no error categories found")
    registry = load_registry()

    files = sorted(VECTORS.glob("*.json"))
    if not files:
        fail("vectors: no vector files found")
    total = sum(check_vector_file(path, registry, defined, categories) for path in files)
    for schema_path in sorted(SCHEMAS.glob("*.schema.json")):
        stem = schema_path.name[: -len(".schema.json")]
        if stem != "common" and not (VECTORS / f"{stem}.json").is_file():
            fail(f"{schema_path.relative_to(COMMON)}: no vector file {stem}.json")

    for message in errors:
        print(f"error: {message}")
    print(f"{len(files)} vector files, {total} vectors, {len(defined)} spec IDs, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
