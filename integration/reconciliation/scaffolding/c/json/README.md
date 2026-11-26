# C JSON

This package is a small generic JSON parser library in C.

The implementation lives in [json.c](json.c), with declarations in
[json.h](json.h).

## Notes

- The parser builds a generic JSON value tree.
- Supported JSON value kinds are null, boolean, number, string, array, and object.
- The package also includes helpers to read a file, print parsed JSON, and free
  the resulting tree.

## Build

```bash
cd scaffolding/c/json
cmake -S . -B build
cmake --build build
```

This package builds a static library, not an executable.
