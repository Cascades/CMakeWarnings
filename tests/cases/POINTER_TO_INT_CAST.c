int to_int(int *p)
{
    return (int)p;      // uw-warn: 64-bit pointer to 32-bit int
}
