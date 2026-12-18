// Clang reports this as an error by default in C++17; -Wno-error= makes it a warning to test.
// uw-options CLANG: -Wno-error=register
// uw-options MSVC: /std:c++17
int reg(int x)
{
    register int r = x; // uw-warn: register is not a storage class in C++17
    return r;
}
