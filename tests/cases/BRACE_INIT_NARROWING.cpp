// Clang reports this as an error by default; -Wno-error= makes it a warning to test.
// uw-options CLANG: -Wno-error=c++11-narrowing
int narrow(double d)
{
    int a[] = { d };    // uw-warn: double narrowed to int in braces
    return a[0];
}
