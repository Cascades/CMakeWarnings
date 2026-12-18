int misleading(int x)
{
    int r = 0;
    if (x)          // uw-warn: GCC reports the if
        r = 1;
        r = 2;      // uw-warn: indented as if guarded by the if
    return r;
}
