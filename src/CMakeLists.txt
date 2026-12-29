# ESP-IDF component for src/. PlatformIO builds lib/ on its own.
idf_component_register(
    SRCS "main.c" "vcom.c"
    INCLUDE_DIRS "../include"
    REQUIRES driver soc ulp app_update
    # The sample songs. platformio.ini has to list them too.
    EMBED_FILES "../data/music/ode.mp3" "../data/music/bells.mp3"
)

# ULP RISC-V program in ../ulp (VCOM toggle). Its symbols are
# exported to vcom.c as ulp_<name> through "ulp_main.h".
set(ulp_app_name ulp_main)
set(ulp_sources "../ulp/vcom.c")
set(ulp_exp_dep_srcs "vcom.c")
ulp_embed_binary(${ulp_app_name} "${ulp_sources}" "${ulp_exp_dep_srcs}")
