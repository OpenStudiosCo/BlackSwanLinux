cmake_minimum_required(VERSION 3.20)
project(blackswan_shell LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)

option(BLACKSWAN_SHELL "Build the Qt Quick shell" ON)
option(BLACKSWAN_TESTS "Build the unit tests" ON)

add_library(blackswan_capture STATIC lib/capture/scheduler.cpp lib/capture/capture.cpp lib/capture/lockstate.cpp)
add_library(blackswan_presentation STATIC lib/presentation/policy.cpp)

if(NOT BLACKSWAN_SHELL)
  return()
endif()

set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Quick Gui Qml DBus)
find_package(KPipeWire REQUIRED)
find_package(KF6Config REQUIRED)
find_package(KF6ColorScheme REQUIRED)
find_path(PIPEWIRE_INCLUDE_DIR pipewire/pipewire.h PATH_SUFFIXES pipewire-0.3 REQUIRED)
find_path(SPA_INCLUDE_DIR spa/param/props.h PATH_SUFFIXES spa-0.2 REQUIRED)
find_library(PIPEWIRE_LIBRARY pipewire-0.3 REQUIRED)

# Prefer system KF6 development files. A documented local extract may be
# supplied with BLACKSWAN_KF6_DEV_PREFIX or the environment variable of the
# same name. The historical build/kf6-dev fallback remains only when system
# headers are absent.
set(_blackswan_kf6_prefix "")
if(DEFINED BLACKSWAN_KF6_DEV_PREFIX AND NOT BLACKSWAN_KF6_DEV_PREFIX STREQUAL "")
  set(_blackswan_kf6_prefix "${BLACKSWAN_KF6_DEV_PREFIX}")
elseif(DEFINED ENV{BLACKSWAN_KF6_DEV_PREFIX} AND NOT "$ENV{BLACKSWAN_KF6_DEV_PREFIX}" STREQUAL "")
  set(_blackswan_kf6_prefix "$ENV{BLACKSWAN_KF6_DEV_PREFIX}")
elseif(NOT EXISTS "/usr/include/KF6/KService/KService" OR NOT EXISTS "/usr/include/KF6/KIOGui/KIO/ApplicationLauncherJob")
  set(_blackswan_kf6_candidate "${CMAKE_CURRENT_SOURCE_DIR}/../build/kf6-dev/usr")
  if(EXISTS "${_blackswan_kf6_candidate}/include/KF6/KService/KService")
    set(_blackswan_kf6_prefix "${_blackswan_kf6_candidate}")
    message(WARNING "Using local KF6 development extract at ${_blackswan_kf6_prefix}. Install libkf6service-dev and libkf6kio-dev for a documented system build.")
  endif()
endif()
if(NOT _blackswan_kf6_prefix STREQUAL "")
  list(PREPEND CMAKE_PREFIX_PATH "${_blackswan_kf6_prefix}")
endif()
find_package(KF6Service REQUIRED)
find_package(KF6KIO REQUIRED)

set(BLACKSWAN_SERVICE_SOURCES
    services/desktopfile.cpp services/catalog.cpp services/launcher.cpp
    services/systemmonitor.cpp services/wallpaper.cpp
    lib/capabilities/applicationidentity.cpp lib/capabilities/applicationcatalogue.cpp
    lib/capabilities/preferredapplications.cpp lib/capabilities/applicationlaunchbackend.cpp
    platform/kde/applications/kservicecatalogue.cpp platform/kde/applications/shortcuts.cpp
    platform/kde/applications/kpreferredapplications.cpp platform/kde/applications/kiolaunchbackend.cpp
    platform/kde/applications/productionlauncher.cpp
    platform/fake/fixturecatalogue.cpp platform/fake/fakesystemmonitor.cpp
    platform/fake/fixturelaunchbackend.cpp platform/fake/fixturepreferredapplications.cpp)
set(BLACKSWAN_TRAY_SOURCES
    platform/linux/session/desktopsession.cpp
    platform/linux/audio/audioprovider.cpp
    platform/linux/audio/pipewireaudio.cpp
    platform/linux/network/networkprovider.cpp
    platform/linux/network/networkmanager.cpp
    platform/linux/power/powerprovider.cpp
    platform/linux/power/upower.cpp
    platform/linux/statusnotifier/statusnotifierhost.cpp
    platform/fake/faketray.cpp)
set(BLACKSWAN_TRAY_INCLUDES
    lib/capture lib/presentation lib/config lib/capabilities lib/relations services
    platform/kde/theme platform/kde/applications
    platform/linux/session platform/linux/audio platform/linux/network
    platform/linux/power platform/linux/statusnotifier platform/fake)

add_executable(blackswan-shell shell/main.cpp lib/capture/runtime.cpp lib/capture/lockwatcher.cpp lib/capture/pipewirebridge.cpp
               lib/capture/harness.cpp ${BLACKSWAN_SERVICE_SOURCES}
               lib/presentation/controller.cpp lib/presentation/geometry.cpp lib/presentation/animation.cpp
               lib/presentation/taskbarlayout.cpp lib/presentation/popupplacement.cpp
               lib/presentation/taskbarmetrics.cpp
               lib/presentation/taskbarorganisation.cpp lib/relations/relationships.cpp
               platform/kwin/showdesktop.cpp
               lib/config/desktopconfig.cpp platform/kde/theme/themesession.cpp ${BLACKSWAN_TRAY_SOURCES})
target_include_directories(blackswan-shell PRIVATE ${BLACKSWAN_TRAY_INCLUDES} ${PIPEWIRE_INCLUDE_DIR} ${SPA_INCLUDE_DIR}
                           platform/kwin)
target_link_libraries(blackswan-shell PRIVATE blackswan_capture blackswan_presentation Qt6::Quick Qt6::Gui Qt6::Qml Qt6::DBus K::KPipeWire KF6::ConfigCore KF6::ColorScheme KF6::Service KF6::KIOGui ${PIPEWIRE_LIBRARY})

if(NOT BLACKSWAN_TESTS)
  return()
endif()

find_package(Qt6 REQUIRED COMPONENTS Test)
enable_testing()
set(BLACKSWAN_TESTS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../tests/shell")

add_executable(test_capture ${BLACKSWAN_TESTS_DIR}/test_capture.cpp)
target_include_directories(test_capture PRIVATE lib/capture)
target_link_libraries(test_capture PRIVATE blackswan_capture Qt6::Test)
add_test(NAME capture COMMAND test_capture)

add_executable(test_lock ${BLACKSWAN_TESTS_DIR}/test_lock.cpp lib/capture/runtime.cpp lib/capture/lockwatcher.cpp)
target_include_directories(test_lock PRIVATE lib/capture)
target_link_libraries(test_lock PRIVATE blackswan_capture Qt6::DBus Qt6::Test)
add_test(NAME lock COMMAND test_lock)

add_executable(test_kpipewire ${BLACKSWAN_TESTS_DIR}/test_kpipewire.cpp lib/capture/pipewirebridge.cpp)
target_include_directories(test_kpipewire PRIVATE lib/capture)
target_link_libraries(test_kpipewire PRIVATE Qt6::Quick Qt6::Test K::KPipeWire)
add_test(NAME kpipewire COMMAND test_kpipewire)
set_tests_properties(kpipewire PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_services ${BLACKSWAN_TESTS_DIR}/test_services.cpp services/desktopfile.cpp services/catalog.cpp services/launcher.cpp services/wallpaper.cpp
               lib/capabilities/applicationidentity.cpp lib/capabilities/applicationcatalogue.cpp
               lib/capabilities/preferredapplications.cpp lib/capabilities/applicationlaunchbackend.cpp
               platform/kde/applications/kservicecatalogue.cpp platform/kde/applications/shortcuts.cpp
               platform/kde/applications/kpreferredapplications.cpp platform/kde/applications/kiolaunchbackend.cpp
               platform/fake/fixturecatalogue.cpp platform/fake/fixturelaunchbackend.cpp
               platform/fake/fixturepreferredapplications.cpp)
target_include_directories(test_services PRIVATE ${BLACKSWAN_TRAY_INCLUDES})
target_link_libraries(test_services PRIVATE Qt6::Gui Qt6::DBus Qt6::Test KF6::ConfigCore KF6::Service KF6::KIOGui)
add_test(NAME services COMMAND test_services)

add_executable(test_presentation ${BLACKSWAN_TESTS_DIR}/test_presentation.cpp)
target_include_directories(test_presentation PRIVATE lib/presentation)
target_link_libraries(test_presentation PRIVATE blackswan_presentation Qt6::Test)
add_test(NAME presentation COMMAND test_presentation)

add_executable(test_layout ${BLACKSWAN_TESTS_DIR}/test_layout.cpp lib/presentation/taskbarlayout.cpp)
target_include_directories(test_layout PRIVATE lib/presentation)
target_link_libraries(test_layout PRIVATE Qt6::Core Qt6::Test)
add_test(NAME layout COMMAND test_layout)
set_tests_properties(layout PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_popup ${BLACKSWAN_TESTS_DIR}/test_popup.cpp lib/presentation/popupplacement.cpp)
target_include_directories(test_popup PRIVATE lib/presentation)
target_link_libraries(test_popup PRIVATE Qt6::Core Qt6::Test)
add_test(NAME popup COMMAND test_popup)
set_tests_properties(popup PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_metrics ${BLACKSWAN_TESTS_DIR}/test_metrics.cpp lib/presentation/taskbarmetrics.cpp)
target_include_directories(test_metrics PRIVATE lib/presentation)
target_link_libraries(test_metrics PRIVATE Qt6::Gui Qt6::Test)
add_test(NAME metrics COMMAND test_metrics)
set_tests_properties(metrics PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_organisation ${BLACKSWAN_TESTS_DIR}/test_organisation.cpp lib/presentation/taskbarorganisation.cpp)
target_include_directories(test_organisation PRIVATE lib/presentation)
target_link_libraries(test_organisation PRIVATE Qt6::Core Qt6::Test)
add_test(NAME organisation COMMAND test_organisation)
set_tests_properties(organisation PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_relations ${BLACKSWAN_TESTS_DIR}/test_relations.cpp lib/relations/relationships.cpp
               lib/capabilities/applicationidentity.cpp)
target_include_directories(test_relations PRIVATE lib/relations lib/capabilities)
target_link_libraries(test_relations PRIVATE Qt6::Core Qt6::Test)
add_test(NAME relations COMMAND test_relations)

add_executable(test_config ${BLACKSWAN_TESTS_DIR}/test_config.cpp lib/config/desktopconfig.cpp)
target_include_directories(test_config PRIVATE lib/config)
target_link_libraries(test_config PRIVATE Qt6::Core Qt6::Test)
add_test(NAME config COMMAND test_config)
set_tests_properties(config PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

add_executable(test_capabilities ${BLACKSWAN_TESTS_DIR}/test_capabilities.cpp
               lib/capabilities/applicationidentity.cpp lib/capabilities/applicationcatalogue.cpp
               lib/capabilities/preferredapplications.cpp lib/capabilities/applicationlaunchbackend.cpp
               platform/fake/fixturecatalogue.cpp platform/fake/fakesystemmonitor.cpp
               platform/fake/fixturelaunchbackend.cpp platform/fake/fixturepreferredapplications.cpp
               services/systemmonitor.cpp services/desktopfile.cpp services/catalog.cpp services/launcher.cpp
               platform/kde/applications/kservicecatalogue.cpp platform/kde/applications/shortcuts.cpp
               platform/kde/applications/kpreferredapplications.cpp platform/kde/applications/kiolaunchbackend.cpp
               lib/config/desktopconfig.cpp platform/kde/theme/themesession.cpp)
target_include_directories(test_capabilities PRIVATE ${BLACKSWAN_TRAY_INCLUDES})
target_link_libraries(test_capabilities PRIVATE Qt6::Gui Qt6::DBus Qt6::Test KF6::ConfigCore KF6::ColorScheme KF6::Service KF6::KIOGui)
add_test(NAME capabilities COMMAND test_capabilities)
set_tests_properties(capabilities PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

# Needs the installed QML modules, so it is run on request.
add_executable(test_qml ${BLACKSWAN_TESTS_DIR}/test_qml.cpp lib/capture/runtime.cpp lib/capture/lockwatcher.cpp lib/capture/pipewirebridge.cpp
               lib/capture/harness.cpp ${BLACKSWAN_SERVICE_SOURCES}
               lib/presentation/controller.cpp lib/presentation/geometry.cpp lib/presentation/animation.cpp
               lib/presentation/taskbarlayout.cpp lib/presentation/popupplacement.cpp
               lib/presentation/taskbarmetrics.cpp
               lib/presentation/taskbarorganisation.cpp lib/relations/relationships.cpp
               platform/kwin/showdesktop.cpp
               lib/config/desktopconfig.cpp platform/kde/theme/themesession.cpp ${BLACKSWAN_TRAY_SOURCES})
target_include_directories(test_qml PRIVATE ${BLACKSWAN_TRAY_INCLUDES} ${PIPEWIRE_INCLUDE_DIR} ${SPA_INCLUDE_DIR}
                           platform/kwin)
target_compile_definitions(test_qml PRIVATE BLACKSWAN_SOURCE="${CMAKE_CURRENT_SOURCE_DIR}/..")
target_link_libraries(test_qml PRIVATE blackswan_capture blackswan_presentation Qt6::Quick Qt6::Gui Qt6::Qml Qt6::DBus Qt6::Test K::KPipeWire KF6::ConfigCore KF6::ColorScheme KF6::Service KF6::KIOGui ${PIPEWIRE_LIBRARY})

add_executable(test_tray ${BLACKSWAN_TESTS_DIR}/test_tray.cpp ${BLACKSWAN_TRAY_SOURCES})
target_include_directories(test_tray PRIVATE ${BLACKSWAN_TRAY_INCLUDES} ${PIPEWIRE_INCLUDE_DIR} ${SPA_INCLUDE_DIR})
target_link_libraries(test_tray PRIVATE Qt6::Core Qt6::DBus Qt6::Test KF6::ConfigCore ${PIPEWIRE_LIBRARY})
add_test(NAME tray COMMAND test_tray)
set_tests_properties(tray PROPERTIES ENVIRONMENT "QT_QPA_PLATFORM=offscreen")

# Drives the KDE System Settings modules for the appearance checks.
find_package(KF6KCMUtils QUIET)
find_package(Qt6 QUIET COMPONENTS Widgets)
if(KF6KCMUtils_FOUND AND Qt6Widgets_FOUND)
  add_executable(kcm_apply ${BLACKSWAN_TESTS_DIR}/kcm_apply.cpp)
  target_link_libraries(kcm_apply PRIVATE KF6::KCMUtilsQuick Qt6::Widgets Qt6::Qml)
endif()
