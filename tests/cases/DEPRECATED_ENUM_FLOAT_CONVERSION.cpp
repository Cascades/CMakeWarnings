// uw-options GNU: -std=c++20
// uw-options MSVC: /std:c++20
enum A { A1 };

double add(A a, double d)
{
    return a + d;       // uw-warn: arithmetic between an enumeration and a double
}
