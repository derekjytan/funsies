cmake_minimum_required(VERSION 3.16)
project(c-demo LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)
set(CMAKE_C_EXTENSIONS OFF)

add_subdirectory(json)
add_subdirectory(cpr)

add_executable(c-demo
    demo.c)

target_include_directories(c-demo PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}
)

target_link_libraries(c-demo PRIVATE
    c-json-library
    c-cpr-wrapper
)

add_custom_target(run-demo
    COMMAND c-demo
    DEPENDS c-demo
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
)
