// MSVC only diagnoses this with its standard-conforming preprocessor.
// uw-options MSVC: /Zc:preprocessor
#define UW_HAS_FOO defined(UW_FOO)
#if UW_HAS_FOO          /* uw-warn: 'defined' produced by a macro */
int x;
#endif
int y;
