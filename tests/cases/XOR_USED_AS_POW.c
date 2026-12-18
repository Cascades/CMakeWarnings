int power(void)
{
    return 2 ^ 8;       // uw-warn: ^ is xor, not a power
}
