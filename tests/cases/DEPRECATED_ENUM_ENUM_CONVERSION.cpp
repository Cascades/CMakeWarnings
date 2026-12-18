// uw-options GNU: -std=c++20
// uw-options MSVC: /std:c++20
enum A { A1 };
enum B { B1 };

int add(A a, B b)
{
    return a + b;       // uw-warn: arithmetic between different enumerations
}
