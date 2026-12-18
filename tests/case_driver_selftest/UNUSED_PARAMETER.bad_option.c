// selftest-expect: FAIL option complaint
// uw-options GNU: -Wuw-no-such-warning
// uw-options MSVC: /wd99999
int unused_parameter(int unused) { return 0; }  // uw-warn
