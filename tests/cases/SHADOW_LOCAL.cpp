int shadow_local(int x)
{
    int y = x;
    {
        int y = 2;  // uw-warn: hides the outer y
        x += y;
    }
    return x + y;
}
