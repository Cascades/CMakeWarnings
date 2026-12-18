char truncate_constant()
{
    char c = 300;   // uw-warn: 300 does not fit in char (MSVC: C4309 in C++, C4305 in C)
    return c;
}
