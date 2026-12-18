int f(int unused, int x)   // unused parameter
{
    int y = x;
    {
        int y = 2;         // shadows a previous local
        x += y;
    }
    return x + y;
}
