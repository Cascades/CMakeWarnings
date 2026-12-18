// uw-skip MSVC: a literal / 0 is error C2124 whatever the warning options; see DIVISION_BY_ZERO.optimized.c
int divide(int x)
{
    return x / 0;       // uw-warn: division by a literal zero
}
