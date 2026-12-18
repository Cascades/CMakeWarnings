enum A { A1 };
enum B { B1 };

int same(enum A a, enum B b)
{
    return a == b;  // uw-warn: different enumeration types
}
