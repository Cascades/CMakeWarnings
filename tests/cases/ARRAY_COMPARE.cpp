// uw-options GNU: -std=c++20
// uw-options MSVC: /std:c++20
int a[2], b[2];

bool same()
{
    return a == b;      // uw-warn: compares array addresses
}
