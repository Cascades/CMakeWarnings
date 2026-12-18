#include <stdlib.h>

void free_local(void)
{
    int x;
    free(&x);           // uw-warn: x is not on the heap
}
