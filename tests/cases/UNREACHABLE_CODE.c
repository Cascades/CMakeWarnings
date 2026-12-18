int unreachable(int x)
{
    return x;
    x++;            // uw-warn: after the return
}
