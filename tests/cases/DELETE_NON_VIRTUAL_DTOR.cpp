struct Base { virtual void f() = 0; };

void destroy(Base *b)
{
    delete b;           // uw-warn: abstract class without a virtual destructor
}
