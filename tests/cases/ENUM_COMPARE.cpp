// MSVC's C++ compiler only warns from C++20 (C5054); its C5287 is for C.
// uw-options MSVC: /std:c++20
enum A { A1 };
enum B { B1 };

bool same(A a, B b)
{
    return a == b;  // uw-warn: different enumeration types
}
