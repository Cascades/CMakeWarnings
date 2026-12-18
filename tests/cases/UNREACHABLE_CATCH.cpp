struct Base {};
struct Derived : Base {};

void g();

void handlers()
{
    try {
        g();
    }
    catch (Base &) {}
    catch (Derived &) {}    // uw-warn: already caught by the Base handler
}
