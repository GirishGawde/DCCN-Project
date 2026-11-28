cmake_minimum_required(VERSION 3.10)
project(bus_engine CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

set(SOURCES
    src/main.cpp
    src/crc16.cpp
    src/packet.cpp
    src/json_io.cpp
    src/link.cpp
    src/metrics.cpp
    src/strategies.cpp
)

set(HEADERS
    src/crc16.hpp
    src/packet.hpp
    src/rng.hpp
    src/json_io.hpp
    src/link.hpp
    src/metrics.hpp
    src/strategies.hpp
)

add_executable(bus_engine ${SOURCES} ${HEADERS})
