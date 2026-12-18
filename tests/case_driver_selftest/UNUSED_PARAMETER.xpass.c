// selftest-expect: XPASS expected to fail
// uw-xfail GCC, CLANG, MSVC: deliberately marked as failing
int unused_parameter(int unused) { return 0; }  // uw-warn
