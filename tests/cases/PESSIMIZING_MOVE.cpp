// uw-options MSVC: /std:c++17
#include <utility>

struct S {
    S();
    S(S &&);
    S(const S &);
};

S local()
{
    S s;
    return std::move(s);        // uw-warn: prevents copy elision
}

S temporary()
{
    S s = std::move(S());       // uw-warn: moving a temporary prevents elision
    return s;
}
