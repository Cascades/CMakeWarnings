int precedence(int a, int b)
{
    return a << b + 1;  // uw-warn: + binds tighter than <<
}
