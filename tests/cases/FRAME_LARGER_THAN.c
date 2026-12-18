// uw-value: 64
int big(int i)                  /* uw-warn: Clang reports the function */
{                               /* uw-warn */
    volatile char buf[4096];    /* far more than 64 bytes of stack */
    buf[i] = 1;
    return buf[0];
}                               /* uw-warn: GCC reports the end of the function */
