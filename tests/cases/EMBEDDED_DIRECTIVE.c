// uw-options MSVC: /Zc:preprocessor
#define UW_ID(x) x
int x = UW_ID(
#ifdef UW_NOT_DEFINED       /* uw-warn: directive inside macro arguments */
1
#else                       /* uw-warn */
2
#endif                      /* uw-warn */
);
