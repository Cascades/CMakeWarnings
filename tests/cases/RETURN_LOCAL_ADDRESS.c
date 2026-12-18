int *local_address(void)
{
    int x = 0;
    return &x;          // uw-warn: x dies on return
}
