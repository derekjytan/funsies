# C++ starter

Requires a C++17 compiler, CMake 3.20 or newer, Git, and libcurl development
headers with HTTPS support. CMake downloads CPR and nlohmann/json on the first
build, so allow time for that during setup.

On macOS, install the Xcode command-line tools (`xcode-select --install`) and
CMake (`brew install cmake`). The macOS SDK provides libcurl.

On Ubuntu/Debian, install the prerequisites with:

```sh
sudo apt-get update
sudo apt-get install build-essential cmake git libcurl4-openssl-dev
```

On Windows, use WSL with the Ubuntu instructions above.

From this directory, build and run:

```sh
cmake -S . -B build
cmake --build build --parallel
./build/best-deal
```

You should see `Best Deal in Town starter is ready.` The starter parses a small local
JSON string and does not call the API. Replace that example in `main.cpp`
with your solution when your interviewer provides the task. Rebuild after edits.

Use [CPR](https://docs.libcpr.dev/) for HTTP and
[nlohmann/json](https://json.nlohmann.me/) for JSON, or choose your preferred
libraries. `token` reads the `BEST_DEAL_TOKEN` environment variable; see the
[setup instructions](../README.md#api-access).
