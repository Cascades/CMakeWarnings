void callback();

int always()
{
    if (callback)       // uw-warn: a function's address is never null
        return 1;
    return 0;
}
