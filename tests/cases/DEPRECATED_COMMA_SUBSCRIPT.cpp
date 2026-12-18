// uw-options GNU: -std=c++20
// uw-options MSVC: /std:c++20
int subscript(int *a, int i, int j)
{
    return a[i, j];     // uw-warn: comma in a subscript is deprecated in C++20
}
