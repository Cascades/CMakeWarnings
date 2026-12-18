void mismatch()
{
    int *p = new int[4];
    delete p;           // uw-warn: new[] released with delete
}
