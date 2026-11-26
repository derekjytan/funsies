Colander
========

An extensible package which can be used to:

- deserialize and validate a data structure composed of strings,
  mappings, and lists.

- serialize an arbitrary data structure to a data structure composed
  of strings, mappings, and lists.

It is tested on Python 2.7, 3.5, 3.6, 3.7, 3.8, 3.9, and 3.10, and PyPy 2.7 and PyPy 3.8.

Please see https://docs.pylonsproject.org/projects/colander/en/latest/
for documentation.

See https://github.com/Pylons/colander for in-development version.

Run Test
========

```shell

python3 -m venv venv

source venv/bin/activate 

pip install -e ".[testing]"  

pytest tests --no-cov --tb=no --no-summary # Note some tests may fail and that is ok. We should expect 502 passing tests and 4 failures.
```

Running tests:
```
# Arguments in square brackets are optional, e.g. [--tb=no] is an optional argument that can be passed in to suppress the traceback
# Run all tests
pytest tests/ --no-cov [--tb=no]

# Run all tests, with output on specific tests passing or failing
pytest tests/ --no-cov -v [--tb=no]

# Run specific test
pytest tests/test_colander.py::TestClass::test_function [--tb=no]

# Example of running specific test
pytest tests/test_colander.py::TestInvalid::test_validator_returns_none --no-cov [--tb=no]
```
