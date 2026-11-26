cmake_minimum_required(VERSION 3.16)
project(c-json-library LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

add_library(c-json-library STATIC
    json.c)

target_include_directories(c-json-library PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}
)
