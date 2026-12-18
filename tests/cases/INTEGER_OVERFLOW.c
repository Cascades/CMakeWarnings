int overflow(void)
{
    return 2147483647 + 1;  // uw-warn: signed overflow in a constant
}
