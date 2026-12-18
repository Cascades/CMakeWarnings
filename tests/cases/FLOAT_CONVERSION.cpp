int to_int(double d)
{
    int i = d;      // uw-warn: double to int drops the fraction
    return i;
}
