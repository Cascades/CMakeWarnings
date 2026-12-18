// GCC 14 and Clang make this an error by default; -Wno-error= keeps it a warning to test.
// uw-options GNU: -Wno-error=return-mismatch
void returns_value(int x)
{
    return x;       // uw-warn: void function returning a value
}
