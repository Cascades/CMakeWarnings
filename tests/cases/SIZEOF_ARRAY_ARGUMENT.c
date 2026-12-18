#include <stddef.h>

size_t size(int a[4])
{
    return sizeof(a);   // uw-warn: size of a pointer
}
