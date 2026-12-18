# These versions apply in this directory only.  SHADOW_LOCAL is GCC 7+ (-Wshadow=local) and
# Clang 4+ (-Wshadow); MEMBER_INIT_ORDER is GCC 4.8+ (-Wreorder) and Clang 10+ (-Wreorder-ctor).
uniform_warnings_set_compilers(GCC 6 CLANG 9)
add_library(old_declared OBJECT old.cpp)
target_uniform_warnings(old_declared ENABLE SHADOW_LOCAL MEMBER_INIT_ORDER)
