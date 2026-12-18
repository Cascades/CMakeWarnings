// uw-xfail MSVC: MSVC's C compiler accepts a trailing zero-length array silently (C++ reports C4200; see ZERO_LENGTH_ARRAY.cpp)
struct S { int n; int data[0]; };   // uw-warn: zero-length array
int size(void) { return sizeof(struct S); }
