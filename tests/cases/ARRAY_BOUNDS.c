// GCC only finds this with optimization.
// uw-options GCC: -O2
int past_end(void)
{
    int a[4] = { 0 };
    return a[4];        // uw-warn: index 4 of int[4]
}
