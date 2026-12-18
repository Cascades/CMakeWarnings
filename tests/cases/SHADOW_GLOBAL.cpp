int g;

int shadow_global()
{
    int g = 1;      // uw-warn: hides the global
    return g;
}
