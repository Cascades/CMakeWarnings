// selftest-expect: FAIL no warning on a marked line
int shadow_local(int x)     // uw-warn: deliberately the wrong line
{
    int y = x;
    {
        int y = 2;
        x += y;
    }
    return x + y;
}
