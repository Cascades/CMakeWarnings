// uw-options GCC: -Wno-format
#include <stdio.h>

void invalid(int i)
{
    printf("%y\n", i);      // uw-warn: %y is not a conversion
}
