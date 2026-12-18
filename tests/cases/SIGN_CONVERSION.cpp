unsigned to_unsigned(int i)
{
    unsigned u = i; // uw-warn: signed to unsigned
    return u;
}
