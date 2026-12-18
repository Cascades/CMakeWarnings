#include <cstring>

struct S {
    S();
    virtual ~S();
    int i;
};

void clear(S *s)
{
    std::memset(s, 0, sizeof *s);   // uw-warn: wipes a non-trivial object
}
