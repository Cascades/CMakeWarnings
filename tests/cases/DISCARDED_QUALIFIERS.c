char *drop_const(const char *p)
{
    char *q = p;    // uw-warn: const dropped
    return q;
}
