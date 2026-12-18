struct S {
    S();
    ~S();
    int i;
};

extern "C" S make();    // uw-warn: C linkage returning a C++ type
