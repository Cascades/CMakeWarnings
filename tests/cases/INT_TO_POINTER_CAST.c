int *to_pointer(int i)
{
    return (int *)i;    // uw-warn: 32-bit int to 64-bit pointer
}
