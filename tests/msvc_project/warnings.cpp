int f(int unused, int x)   // C4100: unreferenced parameter
{
    int y = x;
    {
        int y = 2;         // C4456: declaration hides previous local declaration
        x += y;
    }
    return x + y;
}
