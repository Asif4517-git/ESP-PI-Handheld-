#!/usr/bin/env bash
# Host-side unit tests (no hardware, no ESP32 toolchain needed).
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build
g++ -std=c++17 -Wall -Wextra -O2 -o build/host_test \
    tests/host_test.cpp \
    protocol/frames.c \
    firmware/esp32/src/input/buttons.cpp \
    firmware/esp32/src/power/power_mgr.cpp
./build/host_test
