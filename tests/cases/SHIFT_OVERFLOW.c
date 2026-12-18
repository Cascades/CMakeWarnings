int shift_overflow(void)
{
    return 4 << 30;     // uw-warn: needs 34 bits
}
