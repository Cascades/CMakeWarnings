[[noreturn]] void stop(int x)
{
    if (x)
        return;     // uw-warn: a noreturn function returns
    for (;;) {}
}
