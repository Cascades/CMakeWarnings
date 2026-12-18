#include <string.h>

void clear(char *p)
{
    memset(p, 0, sizeof(p));    // uw-warn: size of the pointer, not the buffer
}
