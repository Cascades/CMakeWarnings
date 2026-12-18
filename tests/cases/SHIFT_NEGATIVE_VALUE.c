int shift_negative(void)
{
    return -1 << 3;     // uw-warn: left shift of a negative value
}
