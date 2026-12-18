int not_first(int a, int b)
{
    return !a == b;     // uw-warn: ! applies to a only
}
