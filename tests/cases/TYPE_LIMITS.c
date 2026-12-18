int always_true(unsigned u)
{
    return u >= 0;  // uw-warn: unsigned is always >= 0
}
