struct NoCopy {
    NoCopy();
    NoCopy(const NoCopy &) = delete;
};

struct Holder {         // uw-warn: MSVC reports the class
    NoCopy n;
    Holder();
    Holder(const Holder &) = default;   // uw-warn: defaulted but deleted
};
