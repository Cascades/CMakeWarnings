// uw-options GCC: -Wno-format
#include <stdio.h>

void insecure(const char *s)
{
    printf(s);              // uw-warn: non-literal format and no arguments
}
