# C CPR

This folder contains a small C wrapper around `libcurl`, modeled after the C++
`cpr` layout in the repo.

Files:

- [cpr.h](cpr.h): wrapper declarations
- [cpr.c](cpr.c): wrapper implementation
- [CMakeLists.txt](CMakeLists.txt): standalone build for the wrapper library

The wrapper exposes a small interface for:

- initializing and shutting down curl
- HTTP `GET` requests
- form-encoded HTTP `POST` requests
- freeing response bodies

## Build

```bash
cd scaffolding/c/cpr
cmake -S . -B build
cmake --build build
```
