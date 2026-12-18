enum A { A1 };
enum B { B1 };

enum B convert(enum A a)
{
    enum B b = a;   // uw-warn: enum A to enum B
    return b;
}
