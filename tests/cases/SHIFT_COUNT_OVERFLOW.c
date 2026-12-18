int shift(int x)
{
    return x << 40;     // uw-warn: wider than int
}
