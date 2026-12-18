int add(a, b)           /* uw-warn: K&R definition */
int a; int b;           /* uw-warn */
{                       /* uw-warn */
    return a + b;
}
