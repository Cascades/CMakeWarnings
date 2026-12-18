int forever(int x)              // uw-warn: GCC reports the function
{                               // uw-warn: Clang reports its body
    return forever(x) + 1;
}                               // uw-warn: MSVC reports the end of the function
