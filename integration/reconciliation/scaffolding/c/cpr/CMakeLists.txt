cmake_minimum_required(VERSION 3.16)
project(c-cpr-wrapper LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

find_package(CURL REQUIRED)

add_library(c-cpr-wrapper STATIC
    cpr.c)

target_include_directories(c-cpr-wrapper PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}
)

target_link_libraries(c-cpr-wrapper PUBLIC CURL::libcurl)
