// uw-options MSVC: /std:c++17
[[nodiscard]] int compute();

void discard()
{
    compute();      // uw-warn: [[nodiscard]] result discarded
}
