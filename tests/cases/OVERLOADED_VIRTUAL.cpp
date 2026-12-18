struct Base {
    virtual void f(int);    // uw-warn: GCC reports the hidden function
};
struct Derived : Base {
    void f(double);         // uw-warn: hides Base::f(int)
};                          // uw-warn: MSVC reports the end of the class
