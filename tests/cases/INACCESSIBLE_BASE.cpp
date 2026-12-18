struct A { int a; };
struct B : A {};
struct C : A, B {};     // uw-warn: the direct A is ambiguous
