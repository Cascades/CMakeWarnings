// uw-options GNU: -std=c++20
// uw-options MSVC: /std:c++20
int bump(int x)
{
    volatile int v = x;
    v++;                // uw-warn: ++ on a volatile is deprecated in C++20
    return v;
}
