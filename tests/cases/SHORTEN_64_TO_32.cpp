#include <cstddef>

int shorten(std::size_t n)
{
    int i = n;      // uw-warn: 64-bit size_t to 32-bit int
    return i;
}
