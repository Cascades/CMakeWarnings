// MSVC only diagnoses this with its standard-conforming preprocessor.
// uw-options MSVC: /Zc:preprocessor
// Clang makes this a warning only in Microsoft mode, where it is an error by default.
// uw-options CLANG: -fms-extensions -Wno-error=invalid-token-paste
#define UW_PASTE(a, b) a ## b
int x = UW_PASTE(+, 1);     // uw-warn: '+1' is not one token
