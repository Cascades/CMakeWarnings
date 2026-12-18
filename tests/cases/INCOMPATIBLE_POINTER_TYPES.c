// GCC 14 makes this an error by default; -Wno-error= keeps it a warning to test.
// uw-options GCC: -Wno-error=incompatible-pointer-types
int incompatible(void)
{
    float f = 0;
    int *p = &f;    // uw-warn: float * to int *
    return *p;
}
