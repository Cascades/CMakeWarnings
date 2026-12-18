char s[3] = "abc";      // uw-warn: no room for the terminating null

int exported(void) { return s[0]; }
