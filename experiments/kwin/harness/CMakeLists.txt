cmake_minimum_required(VERSION 3.20)
project(blackswan_harness LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Quick Qml Gui)
find_package(KPipeWire REQUIRED)

add_library(blackswantestplugin MODULE harness.cpp)
target_link_libraries(blackswantestplugin PRIVATE Qt6::Quick Qt6::Qml K::KPipeWire)
set(out ${CMAKE_BINARY_DIR}/qml/BlackSwan/Test)
set_target_properties(blackswantestplugin PROPERTIES LIBRARY_OUTPUT_DIRECTORY ${out})
add_custom_command(TARGET blackswantestplugin POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy ${CMAKE_CURRENT_SOURCE_DIR}/qmldir.in ${out}/qmldir)
