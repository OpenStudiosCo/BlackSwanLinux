cmake_minimum_required(VERSION 3.20)
project(blackswan_shell LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)

option(BLACKSWAN_SHELL "Build the Qt Quick shell" ON)
option(BLACKSWAN_TESTS "Build the unit tests" ON)

add_library(blackswan_capture STATIC capture/scheduler.cpp capture/capture.cpp capture/lockstate.cpp)
add_library(blackswan_presentation STATIC presentation/policy.cpp)

if(NOT BLACKSWAN_SHELL)
  return()
endif()

set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Quick Gui Qml DBus)
find_package(KPipeWire REQUIRED)
find_package(KF6Config REQUIRED)

add_executable(blackswan-shell main.cpp capture/runtime.cpp capture/lockwatcher.cpp capture/pipewirebridge.cpp
               capture/harness.cpp services/desktopfile.cpp services/catalog.cpp services/launcher.cpp
               presentation/controller.cpp presentation/geometry.cpp presentation/animation.cpp theme/themesession.cpp)
target_include_directories(blackswan-shell PRIVATE services)
target_link_libraries(blackswan-shell PRIVATE blackswan_capture blackswan_presentation Qt6::Quick Qt6::Gui Qt6::Qml Qt6::DBus K::KPipeWire KF6::ConfigCore)

if(NOT BLACKSWAN_TESTS)
  return()
endif()

find_package(Qt6 REQUIRED COMPONENTS Test)
enable_testing()
add_executable(test_capture tests/test_capture.cpp)
target_include_directories(test_capture PRIVATE capture)
target_link_libraries(test_capture PRIVATE blackswan_capture Qt6::Test)
add_test(NAME capture COMMAND test_capture)

add_executable(test_lock tests/test_lock.cpp capture/runtime.cpp capture/lockwatcher.cpp)
target_include_directories(test_lock PRIVATE capture)
target_link_libraries(test_lock PRIVATE blackswan_capture Qt6::DBus Qt6::Test)
add_test(NAME lock COMMAND test_lock)

add_executable(test_kpipewire tests/test_kpipewire.cpp capture/pipewirebridge.cpp)
target_include_directories(test_kpipewire PRIVATE capture)
target_link_libraries(test_kpipewire PRIVATE Qt6::Quick Qt6::Test K::KPipeWire)
add_test(NAME kpipewire COMMAND test_kpipewire)
set_tests_properties(kpipewire PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_services tests/test_services.cpp services/desktopfile.cpp services/catalog.cpp services/launcher.cpp)
target_include_directories(test_services PRIVATE services)
target_link_libraries(test_services PRIVATE Qt6::Gui Qt6::Test)
add_test(NAME services COMMAND test_services)

add_executable(test_presentation tests/test_presentation.cpp)
target_include_directories(test_presentation PRIVATE presentation)
target_link_libraries(test_presentation PRIVATE blackswan_presentation Qt6::Test)
add_test(NAME presentation COMMAND test_presentation)

# Needs the installed QML modules, so it is run on request.
add_executable(test_qml tests/test_qml.cpp capture/runtime.cpp capture/lockwatcher.cpp capture/pipewirebridge.cpp
               capture/harness.cpp services/desktopfile.cpp services/catalog.cpp services/launcher.cpp
               presentation/controller.cpp presentation/geometry.cpp presentation/animation.cpp theme/themesession.cpp)
target_include_directories(test_qml PRIVATE capture services)
target_compile_definitions(test_qml PRIVATE BLACKSWAN_SOURCE="${CMAKE_CURRENT_SOURCE_DIR}/../..")
target_link_libraries(test_qml PRIVATE blackswan_capture blackswan_presentation Qt6::Quick Qt6::Gui Qt6::Qml Qt6::DBus Qt6::Test K::KPipeWire KF6::ConfigCore)

# Drives the KDE System Settings modules for the appearance checks.
find_package(KF6KCMUtils QUIET)
find_package(Qt6 QUIET COMPONENTS Widgets)
if(KF6KCMUtils_FOUND AND Qt6Widgets_FOUND)
  add_executable(kcm_apply tests/kcm_apply.cpp)
  target_link_libraries(kcm_apply PRIVATE KF6::KCMUtilsQuick Qt6::Widgets Qt6::Qml)
endif()
