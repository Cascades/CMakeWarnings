int assigns(int a, int b)
{
    if (a = b)      // uw-warn: = where == was likely meant
        return 1;
    return 0;
}
