#include "PRAGMA_PACK.h"    /* uw-warn: the header leaves packing changed */
struct S { char c; int i; };
int size(void) { return sizeof(struct S); }
