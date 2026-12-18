void *advance(void *p)
{
    return p + 1;       // uw-warn: arithmetic on void *
}
