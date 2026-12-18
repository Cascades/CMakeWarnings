int comma(int a, int b)
{
    int r = (a, b);     // uw-warn: the left operand does nothing
    return r;
}
