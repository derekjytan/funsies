# C Scaffold

This directory contains the reusable C11 packages and demo for the reconciliation interview:

- [`json`](./json) provides a generic JSON parser.
- [`cpr`](./cpr) provides a small HTTP wrapper around `libcurl`.
- [`demo.c`](./demo.c) demonstrates reading JSON and making an HTTP request with both packages.
- [`demo.json`](./demo.json) is the demo input fixture.

The interview starter is [`../../reconciliation.c`](../../reconciliation.c), and the C exercise text is [`../../questions.md`](../../questions.md). The starter covers Parts 1 and 2 and intentionally contains candidate-facing `TODO` sections.

## C fixture shape

The payment-intent fixtures are arrays of flat objects. Each object contains a string `merchant`, an integer `amt`, and a string `currency`. The C scaffold parses these values into a generic JSON tree; candidates may traverse that tree directly or copy the fields into application-specific structs.

See the [C JSON package](./json/README.md) for its API and build instructions. HTTP requests are covered below.

## libcurl primer

HTTP in C is usually done with `libcurl`. In this scaffold, you do not need to use raw `libcurl` directly because the repository includes a small wrapper in [`cpr`](./cpr).

### Relevant files

- [`cpr/cpr.h`](./cpr/cpr.h): wrapper declarations
- [`cpr/cpr.c`](./cpr/cpr.c): wrapper implementation
- [`cpr/README.md`](./cpr/README.md): wrapper overview

### Available functions

The wrapper exposes a small interface:

- `cpr_init()`: initialize global `libcurl` state
- `cpr_shutdown()`: clean up global `libcurl` state
- `cpr_get(api_key, path, &response)`: send a `GET` request to the scaffold base URL
- `cpr_get_url(url, &response)`: send a `GET` request to a full URL
- `cpr_post_form(api_key, path, form_body, &response)`: send a form-encoded `POST`
- `cpr_free_response(&response)`: free the response body when finished

## Prerequisites

Install CMake 3.16 or newer, a C11 compiler, and the libcurl development files. On Debian or Ubuntu:

```bash
sudo apt-get update
sudo apt-get install -y cmake libcurl4-openssl-dev
```

On Windows, install Visual Studio or Build Tools with C support, CMake, and libcurl development files. If libcurl is installed through vcpkg, configure CMake with the vcpkg toolchain file.

## Build the scaffold demo

From the repository root:

```bash
cmake -S scaffolding/c -B build/c-scaffold
cmake --build build/c-scaffold
```

Run the demo with `scaffolding/c` as its working directory so it can find `demo.json`:

```bash
cd scaffolding/c
../../build/c-scaffold/c-demo
```

## Build the interview starter

From the repository root:

```bash
cmake -S . -B build
cmake --build build
```

Local test mode validates output against the bundled Part 1 totals and Part 2 samples without calling the clearing service:

```bash
./build/reconciliation --local-test \
  part1/payment_intent_fixture_01.json \
  part1/payment_intent_fixture_02.json
```

Live API mode accepts one or more payment-intent fixture paths:

```bash
./build/reconciliation part1/payment_intent_fixture_*.json
```

The starter compiles before the exercise is completed, but it fails at runtime until its `TODO` sections are implemented.
