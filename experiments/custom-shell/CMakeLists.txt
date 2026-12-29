cmake_minimum_required(VERSION 3.20)
project(blackswan_shell LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
find_package(Qt6 REQUIRED COMPONENTS Quick Gui Qml)

add_executable(blackswan-shell main.cpp)
target_link_libraries(blackswan-shell PRIVATE Qt6::Quick Qt6::Gui Qt6::Qml)
