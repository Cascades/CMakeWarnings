int *to_int_pointer(char *p)
{
    return (int *)p;    // uw-warn: alignment 1 to 4
}
