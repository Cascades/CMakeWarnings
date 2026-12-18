char *drop_const(const char *p)
{
    return (char *)p;   // uw-warn: cast removes const
}
