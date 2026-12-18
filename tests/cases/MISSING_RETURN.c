int missing_return(int x)
{
    if (x)
        return 1;
}                   // uw-warn: falls off the end
