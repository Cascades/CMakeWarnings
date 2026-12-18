// uw-options GCC: -Wno-format
#include <stdio.h>

void nonliteral(const char *fmt, int i)
{
    printf(fmt, i);         // uw-warn: format is not a literal
}
