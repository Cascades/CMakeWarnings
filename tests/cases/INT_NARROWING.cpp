short narrow(int i)
{
    short s = i;    // uw-warn: int to short loses precision
    return s;
}
