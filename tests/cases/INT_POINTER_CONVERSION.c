// GCC 14 and Clang make this an error by default; -Wno-error= keeps it a warning to test.
// uw-options GNU: -Wno-error=int-conversion
int *from_int(int x)
{
    int *p = x;     // uw-warn: int to pointer without a cast
    return p;
}
