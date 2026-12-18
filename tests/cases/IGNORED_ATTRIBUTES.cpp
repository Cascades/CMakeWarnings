// uw-options MSVC: /std:c++17
int ignored(int x)
{
    [[nodiscard]] int y = x;    // uw-warn: nodiscard does not apply to a variable
    return y;
}
