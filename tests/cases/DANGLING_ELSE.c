int dangling(int a, int b)
{
    int r = 0;
    if (a)          // uw-warn: GCC reports the outer if
        if (b)
            r = 1;
    else            // uw-warn: belongs to the inner if
        r = 2;
    return r;
}
