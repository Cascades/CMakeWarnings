// uw-xfail MSVC: in C, MSVC only reports this when /W2 or higher is set; /w14267 alone does not raise it (C++ is fine; see SHORTEN_64_TO_32.cpp)
#include <stddef.h>

int shorten(size_t n)
{
    int i = n;      // uw-warn: 64-bit size_t to 32-bit int
    return i;
}
