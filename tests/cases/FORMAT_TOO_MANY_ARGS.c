// uw-options GCC: -Wno-format
#include <stdio.h>

void too_many(int i)
{
    printf("%d\n", i, i);   // uw-warn: one conversion, two arguments
}
