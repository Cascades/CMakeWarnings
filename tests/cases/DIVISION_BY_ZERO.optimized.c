// MSVC's warning comes from the optimizer, after the zero has been propagated.
// uw-options MSVC: /O2
// uw-skip GNU: GCC and Clang only diagnose a constant zero divisor; see DIVISION_BY_ZERO.c
int divide(int x)
{
    int zero = 0;
    return x / zero;    // uw-warn: division by zero
}
