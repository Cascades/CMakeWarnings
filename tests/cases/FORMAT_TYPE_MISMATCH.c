// -Wno-format first: upstream GCC's default (Ubuntu turns -Wformat on).
// uw-options GCC: -Wno-format
#include <stdio.h>

void mismatch(int i)
{
    printf("%s\n", i);  // uw-warn: %s given an int
}
