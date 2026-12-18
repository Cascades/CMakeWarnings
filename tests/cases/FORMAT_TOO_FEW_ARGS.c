// uw-options GCC: -Wno-format
#include <stdio.h>

void too_few(int i)
{
    printf("%d %d\n", i);   // uw-warn: two conversions, one argument
}
