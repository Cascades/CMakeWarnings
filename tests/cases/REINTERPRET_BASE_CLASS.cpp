struct A { int a; };
struct B { int b; };
struct C : A, B {};

B *to_base(C *c)
{
    return reinterpret_cast<B *>(c);    // uw-warn: skips the base-class adjustment
}
