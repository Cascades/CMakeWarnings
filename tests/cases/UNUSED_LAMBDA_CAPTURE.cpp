// uw-options MSVC: /std:c++20
int capture()
{
    int x = 1;
    auto l = [x] { return 0; };     // uw-warn: x is captured but not used
    return l();
}
