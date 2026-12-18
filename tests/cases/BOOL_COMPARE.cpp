bool never(bool b)
{
    return b == 2;  // uw-warn: a bool is never 2
}
