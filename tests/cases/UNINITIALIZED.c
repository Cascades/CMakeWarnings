int uninitialized(void)
{
    int x;
    return x;       // uw-warn: read before written
}
