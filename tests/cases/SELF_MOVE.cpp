#include <utility>

void self(int &x)
{
    x = std::move(x);   // uw-warn: moves x to itself
}
