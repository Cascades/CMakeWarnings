// GCC 14 and Clang make this an error by default; -Wno-error= keeps it a warning to test.
// uw-options GNU: -Wno-error=implicit-int
static x = 1;           // uw-warn: no type, int assumed
int get(void) { return x; }
