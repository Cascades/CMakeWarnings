struct Base { virtual void f(); };
struct Derived : Base { void f(); };    // uw-warn: overrides without 'override'
