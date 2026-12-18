struct P { char c; int i; };    // uw-warn: padding before i

int size(void) { return sizeof(struct P); }
