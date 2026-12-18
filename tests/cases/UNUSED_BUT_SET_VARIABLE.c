void set_only(void)
{
    int x = 0; x = 1;   // uw-warn: written but never read
}
