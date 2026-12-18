// uw-xfail MSVC: MSVC 19.52 reports an unterminated ' as error C2001; no code found that gives warning C5107
// uw-options MSVC: /Zc:preprocessor
#define UW_APOSTROPHE '     uw-warn: unterminated character literal
int x;
