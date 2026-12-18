#include <utility>

struct S {
    S(S &&);
};

S pass_through(S s)
{
    return std::move(s);        // uw-warn: the return already moves
}
