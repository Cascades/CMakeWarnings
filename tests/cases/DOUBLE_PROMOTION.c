double promote(float a, double b)
{
    return a * b;       // uw-warn: a is promoted to double
}
