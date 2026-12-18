cmake_minimum_required(VERSION 3.16)
project(lingmo-systemicons NONE)

include(FeatureSummary)

# Lingmo / Lingmo-dark: LingmoOS's icon theme (src/, links/, dark/, synced with
# lingmo-theme/sync-upstream.sh) as the base, our launcher names aliased to its
# icons and, only where it has none, the app icons drawn by lingmo-theme/generate.py.
# Crule / Crule-dark: the old names, now empty themes inheriting Lingmo / Lingmo-dark.
find_package(Python3 REQUIRED COMPONENTS Interpreter)
set(LINGMO_GEN_OUT ${CMAKE_CURRENT_BINARY_DIR}/lingmo-theme)
set(LINGMO_ICONS_OUT ${CMAKE_CURRENT_BINARY_DIR}/icons)
file(GLOB_RECURSE LINGMO_UPSTREAM_INDEX CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/src/index.theme)
add_custom_command(
    OUTPUT ${LINGMO_GEN_OUT}/stamp
    COMMAND ${CMAKE_COMMAND} -E rm -rf ${LINGMO_GEN_OUT}
    COMMAND Python3::Interpreter ${CMAKE_CURRENT_SOURCE_DIR}/lingmo-theme/generate.py
            --out ${LINGMO_GEN_OUT} --optimize
    COMMAND ${CMAKE_COMMAND} -E touch ${LINGMO_GEN_OUT}/stamp
    DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/lingmo-theme/generate.py
    COMMENT "Drawing the Lingmo app icons"
    VERBATIM)
add_custom_command(
    OUTPUT ${LINGMO_ICONS_OUT}/stamp
    COMMAND ${CMAKE_COMMAND} -E rm -rf ${LINGMO_ICONS_OUT}
    COMMAND Python3::Interpreter ${CMAKE_CURRENT_SOURCE_DIR}/lingmo-theme/assemble.py
            --src ${CMAKE_CURRENT_SOURCE_DIR} --generated ${LINGMO_GEN_OUT} --out ${LINGMO_ICONS_OUT}
    COMMAND ${CMAKE_COMMAND} -E touch ${LINGMO_ICONS_OUT}/stamp
    DEPENDS ${LINGMO_GEN_OUT}/stamp ${CMAKE_CURRENT_SOURCE_DIR}/lingmo-theme/assemble.py ${LINGMO_UPSTREAM_INDEX}
    COMMENT "Assembling the Lingmo icon themes"
    VERBATIM)
add_custom_target(lingmo-icon-theme ALL DEPENDS ${LINGMO_ICONS_OUT}/stamp)

foreach(theme Lingmo Lingmo-dark Crule Crule-dark)
    install(DIRECTORY ${LINGMO_ICONS_OUT}/${theme} DESTINATION ${CMAKE_INSTALL_PREFIX}/share/icons)
endforeach()
# hicolor fallbacks of our app icons, for sessions using another theme
install(DIRECTORY ${LINGMO_GEN_OUT}/icons/hicolor DESTINATION ${CMAKE_INSTALL_PREFIX}/share/icons)
# Neutral plates for third-party icons
install(DIRECTORY ${LINGMO_GEN_OUT}/lingmo-icons/ DESTINATION ${CMAKE_INSTALL_PREFIX}/share/lingmo-icons)

# Third-party app icons on plates: a pacman hook writes the Lingmo-generated theme
# into /var/lib/lingmo-icons (owned by no package); the package owns only the link
install(PROGRAMS lingmo-theme/lingmo-icons-update DESTINATION ${CMAKE_INSTALL_PREFIX}/bin)
install(FILES lingmo-theme/lingmo-icons.hook DESTINATION ${CMAKE_INSTALL_PREFIX}/share/libalpm/hooks)
install(CODE "
    file(MAKE_DIRECTORY \"\$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/share/icons\")
    file(REMOVE \"\$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/share/icons/Lingmo-generated\")
    file(CREATE_LINK /var/lib/lingmo-icons/Lingmo-generated
         \"\$ENV{DESTDIR}${CMAKE_INSTALL_PREFIX}/share/icons/Lingmo-generated\" SYMBOLIC)
")
