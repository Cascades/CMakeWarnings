/* uw-xfail MSVC: MSVC ignores tokens after #else and #endif (see EXTRA_TOKENS.ifdef.c) */
#ifdef UW_NOT_DEFINED
#endif UW_NOT_DEFINED   /* uw-warn: tokens after #endif */
int y;
