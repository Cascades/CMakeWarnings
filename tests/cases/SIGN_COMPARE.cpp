bool less(int i, unsigned u)
{
    return i < u;   // uw-warn: signed compared with unsigned
}
