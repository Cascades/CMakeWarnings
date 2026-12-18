int empty_body(int x)
{
    if (x);         // uw-warn: the if controls nothing
    return 1;
}
