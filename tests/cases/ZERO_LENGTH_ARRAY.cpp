struct S { int n; int data[0]; };   // uw-warn: zero-length array
int size() { return sizeof(S); }
