// GCC only finds this with optimization.
// uw-options GCC: -O2
void store_null(void)
{
    *(int *)0 = 0;      // uw-warn: writes through a null pointer
}
