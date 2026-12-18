int g;

int f(int x)
{
    int g = x;                 // shadows a global
    int y = x;
    { int y = 2; x += y; }     // shadows a previous local
    return x + y + g;
}
