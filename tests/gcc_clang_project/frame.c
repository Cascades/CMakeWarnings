int big(int i)
{
    volatile char buf[4096];   /* far more than 64 bytes of stack */
    buf[i] = 1;
    return buf[0];
}
