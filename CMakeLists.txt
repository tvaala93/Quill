# Top-level ESP-IDF project file, required by PlatformIO's espidf framework.
cmake_minimum_required(VERSION 3.16)
include($ENV{IDF_PATH}/tools/cmake/project.cmake)
# Shown on the welcome screen and in About Quill. Raise the last number for
# every build that goes on a board.
set(PROJECT_VER "1.0.13")
project(typewriter)
