/* uw-skip GCC: GCC always warns about this; -Wendif-labels only covers #else and #endif (see EXTRA_TOKENS.c) */
#ifdef UW_NOT_DEFINED junk    /* uw-warn: tokens after the macro name */
#endif
int y;
